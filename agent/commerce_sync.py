"""
Módulo de Integração com E-commerce & Notificações de Pós-Venda:
- Sincronização e cadastro de produtos no ERP Bling (API REST v3)
- Publicação de anúncios na Shopee Open Platform
- Disparo de notificações via WhatsApp (Evolution API) em sincronia com o n8n
"""

import base64
import hashlib
import hmac
import json
import os
import re
import tempfile
import threading
import time
import requests
from pathlib import Path
from typing import Any, Callable, Dict, MutableMapping, Optional, Union


class FileIdempotencyStore:
    """Thread-safe JSON file idempotency store with TTL and atomic writes."""

    def __init__(
        self,
        file_path: Union[str, Path],
        ttl_seconds: Optional[float] = 86400.0,
        clock_fn: Optional[Callable[[], float]] = None,
    ):
        self.file_path = os.path.abspath(str(file_path))
        self.ttl_seconds = None if ttl_seconds is None else max(0.0, float(ttl_seconds))
        self._clock = clock_fn or time.time
        self._lock = threading.Lock()

    def _load_unlocked(self) -> tuple[Dict[str, Dict[str, Any]], bool]:
        if not os.path.exists(self.file_path):
            return {}, False
        try:
            with open(self.file_path, "r", encoding="utf-8") as handle:
                raw = json.load(handle)
        except (OSError, ValueError):
            return {}, False
        if not isinstance(raw, dict):
            return {}, False

        now = self._clock()
        cleaned: Dict[str, Dict[str, Any]] = {}
        dirty = False
        for key, entry in raw.items():
            if not isinstance(key, str) or not isinstance(entry, dict) or "value" not in entry:
                dirty = True
                continue
            expires_at = entry.get("expires_at")
            if expires_at is not None and now >= float(expires_at):
                dirty = True
                continue
            cleaned[key] = {"value": entry["value"], "expires_at": expires_at}
        return cleaned, dirty

    def _save_unlocked(self, data: Dict[str, Dict[str, Any]]) -> None:
        parent = os.path.dirname(self.file_path) or "."
        os.makedirs(parent, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(prefix=".idem_", suffix=".tmp", dir=parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(data, handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, self.file_path)
        except Exception:
            if os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
            raise

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            data, dirty = self._load_unlocked()
            if dirty:
                self._save_unlocked(data)
            entry = data.get(key)
            return dict(entry["value"]) if entry is not None else default

    def __contains__(self, key: object) -> bool:
        return isinstance(key, str) and self.get(key) is not None

    def __getitem__(self, key: str) -> Dict[str, Any]:
        value = self.get(key)
        if value is None:
            raise KeyError(key)
        return value

    def __setitem__(self, key: str, value: Dict[str, Any]) -> None:
        with self._lock:
            data, _ = self._load_unlocked()
            expires_at = None if self.ttl_seconds is None else self._clock() + self.ttl_seconds
            data[key] = {"value": dict(value), "expires_at": expires_at}
            self._save_unlocked(data)

    def __len__(self) -> int:
        with self._lock:
            data, dirty = self._load_unlocked()
            if dirty:
                self._save_unlocked(data)
            return len(data)

    def prune(self) -> int:
        with self._lock:
            if not os.path.exists(self.file_path):
                return 0
            try:
                with open(self.file_path, "r", encoding="utf-8") as handle:
                    raw = json.load(handle)
                before = len(raw) if isinstance(raw, dict) else 0
            except (OSError, ValueError):
                before = 0
            data, dirty = self._load_unlocked()
            if dirty:
                self._save_unlocked(data)
            return max(0, before - len(data))


def verify_shopify_hmac(
    raw_body: bytes,
    hmac_header: Optional[str],
    secret: Optional[str] = None,
) -> bool:
    """Validate base64-encoded X-Shopify-Hmac-Sha256 header against raw request bytes."""
    secret_val = (secret if secret is not None else os.getenv("SHOPIFY_WEBHOOK_SECRET", "")).strip()
    if not secret_val or not hmac_header or not isinstance(raw_body, (bytes, bytearray)):
        return False
    digest = hmac.new(secret_val.encode("utf-8"), bytes(raw_body), hashlib.sha256).digest()
    expected = base64.b64encode(digest).decode("ascii")
    return hmac.compare_digest(expected, str(hmac_header).strip())


class CommerceSync:
    def __init__(
        self,
        bling_api_key: Optional[str] = None,
        evolution_url: Optional[str] = None,
        evolution_key: Optional[str] = None,
        instance_name: Optional[str] = None,
        max_retries: int = 3,
        backoff_base: float = 0.5,
        backoff_max: float = 8.0,
        sleep_fn: Optional[Callable[[float], None]] = None,
        idempotency_store: Optional[MutableMapping[str, Dict[str, Any]]] = None,
    ):
        self.bling_api_key = bling_api_key or os.getenv("BLING_API_KEY", "")
        self.evolution_url = evolution_url or os.getenv("EVOLUTION_API_URL", "http://localhost:8080")
        self.evolution_key = evolution_key or os.getenv("EVOLUTION_API_KEY", "")
        self.instance_name = instance_name or os.getenv("WHATSAPP_INSTANCE_NAME", "estampas_bot")
        self.max_retries = max(0, int(max_retries))
        self.backoff_base = max(0.0, float(backoff_base))
        self.backoff_max = max(self.backoff_base, float(backoff_max))
        self._sleep = sleep_fn or time.sleep
        self._idempotency_store = idempotency_store if idempotency_store is not None else {}

    @staticmethod
    def build_idempotency_key(
        operation: str,
        external_order_id: Optional[str] = None,
        sku: Optional[str] = None,
        extra: Optional[str] = None,
    ) -> Optional[str]:
        """Build a deterministic idempotency key from external_order_id and/or sku."""
        order_part = str(external_order_id or "").strip()
        sku_part = str(sku or "").strip()
        if not order_part and not sku_part:
            return None
        key = f"{operation}:order={order_part or '-'}:sku={sku_part or '-'}"
        if extra:
            key = f"{key}:{str(extra).strip()}"
        return key

    def _get_cached_result(self, idem_key: Optional[str]) -> Optional[Dict[str, Any]]:
        if not idem_key:
            return None
        cached = self._idempotency_store.get(idem_key)
        if cached is None:
            return None
        return {**cached, "idempotent_replay": True, "idempotency_key": idem_key}

    def _record_result(self, idem_key: Optional[str], result: Dict[str, Any]) -> Dict[str, Any]:
        if idem_key:
            self._idempotency_store[idem_key] = dict(result)
        return result

    def _compute_retry_delay(self, response: requests.Response, attempt: int) -> float:
        retry_after_raw = (getattr(response, "headers", None) or {}).get("Retry-After")
        if retry_after_raw is not None:
            try:
                retry_after = float(retry_after_raw)
                if retry_after > 0:
                    return min(retry_after, self.backoff_max)
            except (TypeError, ValueError):
                pass
        return min(self.backoff_base * (2 ** attempt), self.backoff_max)

    def _post_with_retry(
        self,
        url: str,
        payload: Dict[str, Any],
        headers: Dict[str, str],
        timeout: int = 10,
    ) -> requests.Response:
        """POST JSON payload with exponential backoff on HTTP 429 Too Many Requests."""
        for attempt in range(self.max_retries + 1):
            res = requests.post(url, json=payload, headers=headers, timeout=timeout)
            if res.status_code == 429 and attempt < self.max_retries:
                delay = self._compute_retry_delay(res, attempt)
                self._sleep(delay)
                continue
            res.raise_for_status()
            return res
        raise RuntimeError("Unreachable retry loop termination")

    def register_product_bling(self, product_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Cadastra novo SKU de estampa no ERP Bling (API v3).
        """
        idem_key = self.build_idempotency_key(
            "bling",
            external_order_id=product_data.get("external_order_id"),
            sku=product_data.get("sku"),
        )
        cached = self._get_cached_result(idem_key)
        if cached is not None:
            return cached

        endpoint = "https://api.bling.com.br/Api/v3/produtos"
        headers = {
            "Authorization": f"Bearer {self.bling_api_key}",
            "Content-Type": "application/json"
        }
        if idem_key:
            headers["Idempotency-Key"] = idem_key
        payload = {
            "nome": product_data.get("title"),
            "codigo": product_data.get("sku"),
            "preco": product_data.get("price", 89.90),
            "tipo": "P",
            "formato": "S",
            "descricaoCurta": product_data.get("description", "Camiseta 100% Algodão Estonada Premium com estampa autoral.")
        }
        print(f"[*] Registrando produto no Bling ERP: SKU={payload['codigo']} | {payload['nome']}")
        
        # Simulação controlada caso a chave não esteja configurada em dev
        if not self.bling_api_key or "sua_chave" in self.bling_api_key:
            print("[!] Modo Sandbox: Bling API Key não definida no config.env. Registro simulado com sucesso.")
            return self._record_result(
                idem_key,
                {"status": "success", "simulated": True, "sku": payload["codigo"], "id": 1001},
            )

        try:
            res = self._post_with_retry(endpoint, payload, headers, timeout=10)
            return self._record_result(idem_key, res.json())
        except Exception as e:
            print(f"[!] Erro ao registrar produto no Bling: {e}")
            return {"status": "error", "message": str(e)}

    def send_whatsapp_order_update(
        self,
        phone: str,
        customer_name: str,
        status: str,
        tracking_code: Optional[str] = None,
        external_order_id: Optional[str] = None,
        sku: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Envia mensagem transacional via Evolution API de acordo com o status do pedido.
        """
        idem_key = self.build_idempotency_key(
            "whatsapp",
            external_order_id=external_order_id,
            sku=sku,
            extra=status,
        )
        cached = self._get_cached_result(idem_key)
        if cached is not None:
            return cached

        clean_tracking = self.sanitize_tracking_code(tracking_code)
        messages = {
            "producao": f"Olá {customer_name}! Sua estampa exclusiva acabou de entrar na nossa linha de produção têxtil. Logo mais enviamos seu rastreio!",
            "enviado": f"Boa notícia, {customer_name}! Seu pedido foi postado! 🚀 Acompanhe a entrega com o código: {clean_tracking or 'rastreio_pendente'}",
            "entregue": f"Olá {customer_name}! Constatamos que sua camiseta chegou! Esperamos que ame a estampa. Use o cupom VIP10 para 10% OFF na próxima compra!"
        }

        text = messages.get(status, f"Olá {customer_name}, seu pedido teve uma atualização: {status}")
        url = f"{self.evolution_url}/message/sendText/{self.instance_name}"
        headers = {
            "apikey": self.evolution_key,
            "Content-Type": "application/json"
        }
        if idem_key:
            headers["Idempotency-Key"] = idem_key
        payload = {
            "number": phone,
            "options": {"delay": 1200, "presence": "composing"},
            "textMessage": {"text": text}
        }

        print(f"[*] Disparando WhatsApp ({status}) para {phone} via Evolution API...")
        if not self.evolution_key or "sua_evolution" in self.evolution_key:
            print("[!] Modo Sandbox: Evolution API Key não configurada. Disparo simulado:")
            print(f"    Mensagem: '{text}'")
            return self._record_result(
                idem_key,
                {"status": "success", "simulated": True, "recipient": phone},
            )

        try:
            res = self._post_with_retry(url, payload, headers, timeout=10)
            return self._record_result(idem_key, res.json())
        except Exception as e:
            print(f"[!] Erro ao chamar Evolution API: {e}")
            return {"status": "error", "message": str(e)}

    def process_order_webhook(
        self,
        payload: Dict[str, Any],
        event_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Process an incoming POD order/fulfillment webhook idempotently."""
        if not isinstance(payload, dict):
            raise ValueError("Webhook payload must be a JSON object")

        order_id = str(
            payload.get("id")
            or payload.get("order_id")
            or payload.get("order_number")
            or ""
        ).strip()
        if not order_id:
            raise ValueError("Missing order identifier in webhook payload")

        fulfillment_status = str(
            payload.get("fulfillment_status")
            or payload.get("financial_status")
            or payload.get("status")
            or "created"
        ).strip()
        extra_key = str(event_id).strip() if event_id and str(event_id).strip() else fulfillment_status
        idem_key = self.build_idempotency_key(
            "webhook_order",
            external_order_id=order_id,
            extra=extra_key,
        )
        cached = self._get_cached_result(idem_key)
        if cached is not None:
            return cached

        line_items = payload.get("line_items") if isinstance(payload.get("line_items"), list) else []
        first_item = line_items[0] if line_items and isinstance(line_items[0], dict) else {}
        sku = str(first_item.get("sku") or payload.get("sku") or f"POD-{order_id}").strip()
        title = str(first_item.get("title") or payload.get("title") or f"POD Order {order_id}").strip()
        try:
            price = float(first_item.get("price") or payload.get("total_price") or 99.90)
        except (TypeError, ValueError):
            price = 99.90

        bling_result = self.register_product_bling({
            "external_order_id": order_id,
            "sku": sku,
            "title": title,
            "price": price,
        })

        customer = payload.get("customer") if isinstance(payload.get("customer"), dict) else {}
        phone = str(customer.get("phone") or payload.get("phone") or "").strip()
        customer_name = str(
            customer.get("first_name")
            or customer.get("name")
            or payload.get("customer_name")
            or "Cliente"
        ).strip()

        result: Dict[str, Any] = {
            "status": "processed",
            "order_id": order_id,
            "sku": sku,
            "fulfillment_status": fulfillment_status,
            "idempotency_key": idem_key,
            "bling_result": bling_result,
        }
        if phone:
            wa_status = "enviado" if fulfillment_status == "fulfilled" else "producao"
            result["whatsapp_result"] = self.send_whatsapp_order_update(
                phone=phone,
                customer_name=customer_name,
                status=wa_status,
                tracking_code=payload.get("tracking_number"),
                external_order_id=order_id,
                sku=sku,
            )

        return self._record_result(idem_key, result)

    @staticmethod
    def sanitize_tracking_code(tracking_code: Optional[Any]) -> Optional[str]:
        """Normalize tracking code to uppercase alphanumeric/hyphen tokens."""
        if tracking_code is None:
            return None
        cleaned = re.sub(r"[^A-Z0-9_-]", "", str(tracking_code).strip().upper())
        return cleaned if cleaned and any(ch.isalnum() for ch in cleaned) else None

    def process_fulfillment_batch(
        self,
        items: Any,
        default_status: str = "enviado",
    ) -> Dict[str, Any]:
        """Process a batch of fulfillment notifications and summarize failures."""
        if isinstance(items, (str, bytes, dict)) or not hasattr(items, "__iter__"):
            raise ValueError("Batch items must be an iterable of fulfillment objects")

        batch = list(items)
        results, failures = [], []
        errors_by_type: Dict[str, int] = {}

        def _fail(idx: int, order_id: Optional[str], reason: str, message: str) -> None:
            errors_by_type[reason] = errors_by_type.get(reason, 0) + 1
            failures.append({"index": idx, "order_id": order_id, "reason": reason, "error": message})
            results.append({"index": idx, "order_id": order_id, "status": "error", "error": message})

        for idx, item in enumerate(batch):
            if not isinstance(item, dict):
                _fail(idx, None, "invalid_item", "Fulfillment item must be a dict")
                continue
            order_id = str(item.get("order_id") or item.get("external_order_id") or "").strip() or None
            phone = str(item.get("phone") or "").strip()
            if not phone:
                _fail(idx, order_id, "missing_phone", "Missing customer phone")
                continue
            customer_name = str(item.get("customer_name") or "Cliente").strip() or "Cliente"
            status = str(item.get("status") or default_status).strip() or default_status
            raw_tracking = item.get("tracking_code") if item.get("tracking_code") is not None else item.get("tracking_number")
            clean_tracking = self.sanitize_tracking_code(raw_tracking)
            sku = str(item.get("sku") or "").strip() or None
            try:
                wa_res = self.send_whatsapp_order_update(
                    phone=phone, customer_name=customer_name, status=status,
                    tracking_code=clean_tracking, external_order_id=order_id, sku=sku,
                )
            except Exception as exc:
                _fail(idx, order_id, "exception", str(exc))
                continue
            if isinstance(wa_res, dict) and wa_res.get("status") == "error":
                _fail(idx, order_id, "delivery_error", str(wa_res.get("message") or "WhatsApp delivery failed"))
                continue
            results.append({"index": idx, "order_id": order_id, "status": "success", "tracking_code": clean_tracking, "result": wa_res})

        total, failed = len(batch), len(failures)
        succeeded = total - failed
        batch_status = "empty" if total == 0 else ("completed" if failed == 0 else ("failed" if succeeded == 0 else "partial_failure"))
        return {
            "status": batch_status, "total": total, "succeeded": succeeded, "failed": failed,
            "results": results, "failures": failures,
            "failure_summary": {
                "count": failed,
                "order_ids": [f["order_id"] for f in failures if f["order_id"] is not None],
                "errors_by_type": errors_by_type,
            },
        }


if __name__ == "__main__":
    commerce = CommerceSync()
    print("Módulo CommerceSync pronto.")
