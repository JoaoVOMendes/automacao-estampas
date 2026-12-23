import base64
import hashlib
import hmac
import json
import os
import requests

import pytest
import agent.commerce_sync as commerce_mod
from agent.commerce_sync import CommerceSync, FileIdempotencyStore, verify_shopify_hmac


class _FakeResponse:
    def __init__(self, status_code: int, payload=None, headers=None):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}
        self.headers = headers or {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            err = requests.HTTPError(f"HTTP {self.status_code}")
            err.response = self
            raise err


def test_register_product_idempotency_by_external_order_and_sku(monkeypatch):
    calls = []

    def fake_post(url, json=None, headers=None, timeout=10):
        calls.append({"url": url, "json": json, "headers": headers, "timeout": timeout})
        return _FakeResponse(201, {"data": {"id": 9001}, "sku": json["codigo"]})

    monkeypatch.setattr(commerce_mod.requests, "post", fake_post)
    sync = CommerceSync(bling_api_key="test-token-value")

    first = sync.register_product_bling({
        "external_order_id": "ORD-100",
        "sku": "TSHIRT-KITSUNE",
        "title": "Camiseta Kitsune",
        "price": 99.9,
    })
    replay = sync.register_product_bling({
        "external_order_id": "ORD-100",
        "sku": "TSHIRT-KITSUNE",
        "title": "Camiseta Kitsune",
        "price": 99.9,
    })
    other = sync.register_product_bling({
        "external_order_id": "ORD-101",
        "sku": "TSHIRT-KITSUNE",
        "title": "Camiseta Kitsune",
    })

    assert len(calls) == 2
    assert calls[0]["headers"]["Idempotency-Key"] == "bling:order=ORD-100:sku=TSHIRT-KITSUNE"
    assert first["data"]["id"] == 9001
    assert replay["idempotent_replay"] is True
    assert replay["data"]["id"] == 9001
    assert "idempotent_replay" not in other


def test_whatsapp_update_idempotency_per_status_and_legacy_calls(monkeypatch):
    calls = []

    def fake_post(url, json=None, headers=None, timeout=10):
        calls.append({"url": url, "json": json, "headers": headers})
        return _FakeResponse(200, {"status": "sent", "count": len(calls)})

    monkeypatch.setattr(commerce_mod.requests, "post", fake_post)
    sync = CommerceSync(evolution_key="evo-test-token")

    r1 = sync.send_whatsapp_order_update(
        phone="5511999990000",
        customer_name="Ana",
        status="producao",
        external_order_id="ORD-55",
    )
    r1_dup = sync.send_whatsapp_order_update(
        phone="5511999990000",
        customer_name="Ana",
        status="producao",
        external_order_id="ORD-55",
    )
    r2 = sync.send_whatsapp_order_update(
        phone="5511999990000",
        customer_name="Ana",
        status="enviado",
        tracking_code="BR123",
        external_order_id="ORD-55",
    )
    # Without external_order_id/sku, legacy callers are not suppressed.
    legacy_a = sync.send_whatsapp_order_update("5511999990000", "Ana", "entregue")
    legacy_b = sync.send_whatsapp_order_update("5511999990000", "Ana", "entregue")

    assert len(calls) == 4
    assert r1["count"] == 1
    assert r1_dup["idempotent_replay"] is True
    assert r1_dup["count"] == 1
    assert r2["count"] == 2
    assert legacy_a["count"] == 3
    assert legacy_b["count"] == 4


def test_http_429_exponential_backoff_and_retry_after(monkeypatch):
    sleeps = []
    responses = iter([
        _FakeResponse(429, {"error": "rate limited"}),
        _FakeResponse(429, {"error": "rate limited"}, headers={"Retry-After": "1.5"}),
        _FakeResponse(429, {"error": "rate limited"}),
        _FakeResponse(200, {"status": "ok", "id": 42}),
    ])

    def fake_post(url, json=None, headers=None, timeout=10):
        return next(responses)

    monkeypatch.setattr(commerce_mod.requests, "post", fake_post)
    sync = CommerceSync(
        bling_api_key="test-token-value",
        max_retries=3,
        backoff_base=0.5,
        backoff_max=3.0,
        sleep_fn=sleeps.append,
    )

    result = sync.register_product_bling({"sku": "SKU-429", "title": "Teste 429"})

    assert result == {"status": "ok", "id": 42}
    # Attempt 0 -> 0.5 * 2^0 = 0.5; Attempt 1 -> Retry-After 1.5; Attempt 2 -> 0.5 * 2^2 = 2.0
    assert sleeps == [0.5, 1.5, 2.0]


def test_http_429_exhaustion_does_not_poison_idempotency_cache(monkeypatch):
    sleeps = []
    attempts = 0

    def fake_post(url, json=None, headers=None, timeout=10):
        nonlocal attempts
        attempts += 1
        if attempts <= 3:
            return _FakeResponse(429, {"error": "still limited"})
        return _FakeResponse(200, {"status": "recovered", "id": 77})

    monkeypatch.setattr(commerce_mod.requests, "post", fake_post)
    sync = CommerceSync(
        bling_api_key="test-token-value",
        max_retries=2,
        backoff_base=0.25,
        backoff_max=1.0,
        sleep_fn=sleeps.append,
    )

    failed = sync.register_product_bling({"external_order_id": "ORD-ERR", "sku": "SKU-ERR"})
    assert failed["status"] == "error"
    assert sleeps == [0.25, 0.5]

    recovered = sync.register_product_bling({"external_order_id": "ORD-ERR", "sku": "SKU-ERR"})
    assert recovered == {"status": "recovered", "id": 77}


def test_sandbox_mode_respects_idempotency():
    sync = CommerceSync(bling_api_key="", evolution_key="")
    first = sync.register_product_bling({"sku": "SANDBOX-1", "title": "Sandbox"})
    second = sync.register_product_bling({"sku": "SANDBOX-1", "title": "Sandbox"})

    assert first["simulated"] is True
    assert second["simulated"] is True
    assert second["idempotent_replay"] is True


def test_verify_shopify_hmac_validation(monkeypatch):
    secret = "shopify_test_secret_123"
    body = b'{"id": 5001, "line_items": [{"sku": "TSHIRT-KAIJU"}]}'
    valid_sig = base64.b64encode(hmac.new(secret.encode("utf-8"), body, hashlib.sha256).digest()).decode("ascii")

    monkeypatch.setenv("SHOPIFY_WEBHOOK_SECRET", secret)
    assert verify_shopify_hmac(body, valid_sig) is True
    assert verify_shopify_hmac(body + b" ", valid_sig) is False
    assert verify_shopify_hmac(body, "invalid-sig") is False
    assert verify_shopify_hmac(body, None) is False

    monkeypatch.delenv("SHOPIFY_WEBHOOK_SECRET", raising=False)
    assert verify_shopify_hmac(body, valid_sig) is False


def test_process_order_webhook_idempotent(monkeypatch):
    calls = []

    def fake_post(url, json=None, headers=None, timeout=10):
        calls.append({"url": url, "json": json, "headers": headers})
        return _FakeResponse(200, {"status": "ok", "id": len(calls)})

    monkeypatch.setattr(commerce_mod.requests, "post", fake_post)
    sync = CommerceSync(bling_api_key="test-token", evolution_key="evo-token")
    payload = {
        "id": 7788,
        "fulfillment_status": "fulfilled",
        "tracking_number": "BR999",
        "customer": {"first_name": "Lucas", "phone": "5511988887777"},
        "line_items": [{"sku": "TSHIRT-ONI", "title": "Camiseta Oni", "price": "109.90"}],
    }

    first = sync.process_order_webhook(payload, event_id="evt-01")
    replay = sync.process_order_webhook(payload, event_id="evt-01")

    assert first["status"] == "processed"
    assert first["order_id"] == "7788"
    assert first["sku"] == "TSHIRT-ONI"
    assert len(calls) == 2
    assert replay["idempotent_replay"] is True
    assert len(calls) == 2


def test_file_idempotency_store_persists_across_instances(tmp_path, monkeypatch):
    calls = []

    def fake_post(url, json=None, headers=None, timeout=10):
        calls.append(url)
        return _FakeResponse(200, {"status": "ok", "id": len(calls)})

    monkeypatch.setattr(commerce_mod.requests, "post", fake_post)
    store_path = tmp_path / "nested" / "idem.json"
    payload = {"id": 8801, "line_items": [{"sku": "SKU-PERSIST", "title": "Persist"}]}

    first_store = FileIdempotencyStore(store_path, ttl_seconds=3600)
    first = CommerceSync(bling_api_key="tok", idempotency_store=first_store).process_order_webhook(
        payload, event_id="evt-persist"
    )
    second_store = FileIdempotencyStore(store_path, ttl_seconds=3600)
    replay = CommerceSync(bling_api_key="tok", idempotency_store=second_store).process_order_webhook(
        payload, event_id="evt-persist"
    )

    assert first["status"] == "processed"
    assert replay["idempotent_replay"] is True
    assert len(calls) == 1
    assert json.loads(store_path.read_text(encoding="utf-8"))


def test_file_idempotency_store_ttl_expiration(tmp_path):
    now = [1000.0]
    store_path = tmp_path / "ttl.json"
    store = FileIdempotencyStore(store_path, ttl_seconds=30.0, clock_fn=lambda: now[0])
    store["k1"] = {"status": "ok", "n": 1}
    assert "k1" in store
    assert store["k1"] == {"status": "ok", "n": 1}

    now[0] = 1029.9
    assert store.get("k1") == {"status": "ok", "n": 1}

    now[0] = 1030.0
    assert "k1" not in store
    assert store.get("k1") is None
    assert len(store) == 0


def test_file_idempotency_store_atomic_write_preserves_existing(tmp_path, monkeypatch):
    store_path = tmp_path / "atomic.json"
    store = FileIdempotencyStore(store_path, ttl_seconds=60.0)
    store["k1"] = {"status": "initial"}

    def fail_replace(src, dst):
        raise OSError("simulated replace failure")

    monkeypatch.setattr(commerce_mod.os, "replace", fail_replace)
    with pytest.raises(OSError, match="simulated replace failure"):
        store["k2"] = {"status": "broken"}

    monkeypatch.undo()
    reloaded = FileIdempotencyStore(store_path, ttl_seconds=60.0)
    assert reloaded.get("k1") == {"status": "initial"}
    assert reloaded.get("k2") is None
    assert [p.name for p in tmp_path.iterdir()] == ["atomic.json"]


def test_sanitize_tracking_code_normalizes_and_rejects_empty():
    assert CommerceSync.sanitize_tracking_code("  br 123-456\n!@# ") == "BR123-456"
    assert CommerceSync.sanitize_tracking_code("qb_987") == "QB_987"
    assert CommerceSync.sanitize_tracking_code("  ---  ") is None
    assert CommerceSync.sanitize_tracking_code(None) is None


def test_process_fulfillment_batch_sanitizes_tracking_and_is_idempotent(monkeypatch):
    sent = []

    def fake_post(url, json=None, headers=None, timeout=10):
        sent.append(json)
        return _FakeResponse(200, {"status": "sent", "idx": len(sent)})

    monkeypatch.setattr(commerce_mod.requests, "post", fake_post)
    sync = CommerceSync(evolution_key="evo-token")
    items = [
        {"order_id": "ORD-101", "phone": "5511999991111", "customer_name": "Carla", "tracking_code": "  br 998-77\n ", "sku": "SKU-1"},
        {"order_id": "ORD-102", "phone": "5511999992222", "customer_name": "Joao", "tracking_number": "aa1122bb"},
    ]
    first = sync.process_fulfillment_batch(items)
    replay = sync.process_fulfillment_batch(items)

    assert first["status"] == "completed" and first["succeeded"] == 2 and first["failed"] == 0
    assert first["results"][0]["tracking_code"] == "BR998-77"
    assert "BR998-77" in sent[0]["textMessage"]["text"] and "AA1122BB" in sent[1]["textMessage"]["text"]
    assert len(sent) == 2 and replay["results"][0]["result"]["idempotent_replay"] is True


def test_process_fulfillment_batch_partial_failure_summary(monkeypatch):
    def fake_post(url, json=None, headers=None, timeout=10):
        return _FakeResponse(500, {"error": "down"}) if json["number"] == "5511000000000" else _FakeResponse(200, {"status": "sent"})

    monkeypatch.setattr(commerce_mod.requests, "post", fake_post)
    summary = CommerceSync(evolution_key="evo-token").process_fulfillment_batch([
        {"order_id": "ORD-OK", "phone": "5511911112222", "tracking_code": "br-10"},
        {"order_id": "ORD-NOPHONE", "phone": "  ", "tracking_code": "br-20"},
        {"order_id": "ORD-ERR", "phone": "5511000000000", "tracking_code": "br-30"},
        "invalid-entry",
    ])
    assert summary["status"] == "partial_failure" and summary["succeeded"] == 1 and summary["failed"] == 3
    assert summary["failure_summary"] == {
        "count": 3, "order_ids": ["ORD-NOPHONE", "ORD-ERR"],
        "errors_by_type": {"missing_phone": 1, "delivery_error": 1, "invalid_item": 1},
    }
