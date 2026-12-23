"""Plugin interface and stub connectors for Print-on-Demand marketplaces."""

from __future__ import annotations

import csv
import io
import os
from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, Mapping, Optional, Protocol, runtime_checkable
from urllib.parse import urlparse


@runtime_checkable
class MarketplaceConnectorProtocol(Protocol):
    """Structural protocol for marketplace connector plugins."""

    provider_name: str

    def publish_product(
        self,
        product: Mapping[str, Any],
        *,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]: ...

    def get_order_status(self, external_order_id: str) -> Dict[str, Any]: ...

    def sync_inventory(self, sku: str, quantity: int) -> Dict[str, Any]: ...


class MarketplaceConnector(ABC):
    """Abstract base class for Print-on-Demand and e-commerce marketplace connectors."""

    provider_name: str = "base"

    @abstractmethod
    def publish_product(
        self,
        product: Mapping[str, Any],
        *,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Publish or update a catalog product on the target marketplace."""

    @abstractmethod
    def get_order_status(self, external_order_id: str) -> Dict[str, Any]:
        """Fetch fulfillment status for an external order identifier."""

    @abstractmethod
    def sync_inventory(self, sku: str, quantity: int) -> Dict[str, Any]:
        """Synchronize available unit count for a given SKU."""


class _BaseStubConnector(MarketplaceConnector):
    """Shared offline stub implementation with validation and idempotent publish cache."""

    def __init__(self, *, idempotency_store: Optional[Dict[str, Dict[str, Any]]] = None) -> None:
        self._published: Dict[str, Dict[str, Any]] = (
            idempotency_store if idempotency_store is not None else {}
        )

    @staticmethod
    def _validate_product(product: Mapping[str, Any]) -> tuple[str, str]:
        sku = str(product.get("sku") or product.get("sku_pai") or "").strip()
        title = str(product.get("title") or product.get("titulo") or "").strip()
        if not sku:
            raise ValueError("product must define a non-empty 'sku' or 'sku_pai'")
        if not title:
            raise ValueError("product must define a non-empty 'title' or 'titulo'")
        return sku, title

    def _publish_stub(
        self,
        product: Mapping[str, Any],
        *,
        idempotency_key: Optional[str],
        external_id_prefix: str,
        extra: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        sku, title = self._validate_product(product)
        cache_key = idempotency_key or f"{self.provider_name}:{sku}"
        if cache_key in self._published:
            return {**self._published[cache_key], "idempotent_replay": True}

        record: Dict[str, Any] = {
            "provider": self.provider_name,
            "status": "published",
            "mode": "stub",
            "simulated": True,
            "sku": sku,
            "title": title,
            "price": float(product.get("price") or product.get("preco") or 99.90),
            "external_product_id": f"{external_id_prefix}-{sku}",
            "idempotency_key": cache_key,
        }
        if extra:
            record.update(extra)
        self._published[cache_key] = dict(record)
        return record


class PrintfulStubConnector(_BaseStubConnector):
    """Offline Printful POD connector stub for CI and dry-run workflows."""

    provider_name = "printful"

    def __init__(
        self,
        api_token: Optional[str] = None,
        store_id: Optional[str] = None,
        idempotency_store: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> None:
        super().__init__(idempotency_store=idempotency_store)
        self.api_token = api_token if api_token is not None else os.getenv("PRINTFUL_API_KEY", "")
        self.store_id = store_id if store_id is not None else os.getenv("PRINTFUL_STORE_ID", "stub-store")

    def publish_product(
        self,
        product: Mapping[str, Any],
        *,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self._publish_stub(
            product,
            idempotency_key=idempotency_key,
            external_id_prefix="pf-sync",
            extra={"store_id": self.store_id, "fulfillment_type": "pod"},
        )

    def get_order_status(self, external_order_id: str) -> Dict[str, Any]:
        order_id = str(external_order_id or "").strip()
        if not order_id:
            raise ValueError("external_order_id must be non-empty")
        return {
            "provider": self.provider_name,
            "external_order_id": order_id,
            "status": "in_production",
            "simulated": True,
        }

    def sync_inventory(self, sku: str, quantity: int) -> Dict[str, Any]:
        clean_sku = str(sku or "").strip()
        if not clean_sku:
            raise ValueError("sku must be non-empty")
        if int(quantity) < 0:
            raise ValueError("quantity must be >= 0")
        return {
            "provider": self.provider_name,
            "sku": clean_sku,
            "quantity": int(quantity),
            "pod_on_demand": True,
            "simulated": True,
        }


class ShopifyStubConnector(_BaseStubConnector):
    """Offline Shopify storefront connector stub for CI and dry-run workflows."""

    provider_name = "shopify"

    def __init__(
        self,
        shop_domain: Optional[str] = None,
        access_token: Optional[str] = None,
        idempotency_store: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> None:
        super().__init__(idempotency_store=idempotency_store)
        self.shop_domain = (
            shop_domain if shop_domain is not None else os.getenv("SHOPIFY_SHOP_DOMAIN", "demo.myshopify.com")
        )
        self.access_token = (
            access_token if access_token is not None else os.getenv("SHOPIFY_ACCESS_TOKEN", "")
        )

    def publish_product(
        self,
        product: Mapping[str, Any],
        *,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self._publish_stub(
            product,
            idempotency_key=idempotency_key,
            external_id_prefix="sh-prod",
            extra={"shop_domain": self.shop_domain},
        )

    def get_order_status(self, external_order_id: str) -> Dict[str, Any]:
        order_id = str(external_order_id or "").strip()
        if not order_id:
            raise ValueError("external_order_id must be non-empty")
        return {
            "provider": self.provider_name,
            "external_order_id": order_id,
            "status": "unfulfilled",
            "shop_domain": self.shop_domain,
            "simulated": True,
        }

    def sync_inventory(self, sku: str, quantity: int) -> Dict[str, Any]:
        clean_sku = str(sku or "").strip()
        if not clean_sku:
            raise ValueError("sku must be non-empty")
        if int(quantity) < 0:
            raise ValueError("quantity must be >= 0")
        return {
            "provider": self.provider_name,
            "sku": clean_sku,
            "quantity": int(quantity),
            "shop_domain": self.shop_domain,
            "simulated": True,
        }


ConnectorFactory = Callable[..., MarketplaceConnector]

_CONNECTOR_REGISTRY: Dict[str, ConnectorFactory] = {
    "printful": PrintfulStubConnector,
    "shopify": ShopifyStubConnector,
}


def register_connector(name: str, factory: ConnectorFactory, *, overwrite: bool = False) -> None:
    """Register a MarketplaceConnector factory under a normalized provider key."""
    key = str(name or "").strip().lower()
    if not key:
        raise ValueError("connector name must be non-empty")
    if key in _CONNECTOR_REGISTRY and not overwrite:
        raise ValueError(f"connector '{key}' is already registered")
    _CONNECTOR_REGISTRY[key] = factory


def list_connectors() -> List[str]:
    """Return sorted registered marketplace connector names."""
    return sorted(_CONNECTOR_REGISTRY.keys())


DEFAULT_SALE_PRICE = 99.90
DEFAULT_COGS = 42.00
DEFAULT_MARKETPLACE_FEE_PERCENT = 14.0
DEFAULT_TAX_PERCENT = 4.0


def _coerce_non_negative_float(value: Any, fallback: float) -> tuple[float, bool]:
    if value is None or isinstance(value, bool):
        return float(fallback), True
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return float(fallback), True
    return (parsed, False) if parsed >= 0 else (float(fallback), True)


def _derive_sku_from_key(raw_key: str) -> str:
    cleaned = str(raw_key or "").strip()
    if "." in cleaned:
        slug = cleaned.split("_")[0].split(".")[0].upper()
        return f"TSHIRT-{slug}" if slug else "TSHIRT-DEFAULT"
    return cleaned


def calculate_sku_economics(
    sku: str,
    *,
    sale_price: Any = None,
    cogs: Any = None,
    fee_percent: Any = None,
    tax_percent: Any = None,
    quantity: Any = 1,
    default_price: float = DEFAULT_SALE_PRICE,
    default_cogs: float = DEFAULT_COGS,
    default_fee_percent: float = DEFAULT_MARKETPLACE_FEE_PERCENT,
    default_tax_percent: float = DEFAULT_TAX_PERCENT,
) -> Dict[str, Any]:
    """Compute unit and extended COGS, fees, taxes, and estimated net margin for a SKU."""
    clean_sku = str(sku or "").strip()
    if not clean_sku:
        raise ValueError("sku must be non-empty")

    unit_price, price_def = _coerce_non_negative_float(sale_price, default_price)
    unit_cogs, cogs_def = _coerce_non_negative_float(cogs, default_cogs)
    fee_pct, fee_def = _coerce_non_negative_float(fee_percent, default_fee_percent)
    tax_pct, tax_def = _coerce_non_negative_float(tax_percent, default_tax_percent)
    try:
        units = max(0, int(quantity)) if quantity is not None and not isinstance(quantity, bool) else 1
    except (TypeError, ValueError):
        units = 1

    unit_fee = round(unit_price * (fee_pct / 100.0), 2)
    unit_tax = round(unit_price * (tax_pct / 100.0), 2)
    unit_total_cost = round(unit_cogs + unit_fee + unit_tax, 2)
    unit_net_profit = round(unit_price - unit_total_cost, 2)
    margin_percent = round((unit_net_profit / unit_price) * 100.0, 1) if unit_price > 0 else 0.0

    return {
        "sku": clean_sku,
        "quantity": units,
        "sale_price": round(unit_price, 2),
        "cogs": round(unit_cogs, 2),
        "marketplace_fee_percent": round(fee_pct, 2),
        "marketplace_fee": unit_fee,
        "tax_percent": round(tax_pct, 2),
        "taxes": unit_tax,
        "total_cost": unit_total_cost,
        "net_profit": unit_net_profit,
        "margin_percent": margin_percent,
        "total_revenue": round(unit_price * units, 2),
        "total_cogs": round(unit_cogs * units, 2),
        "total_net_profit": round(unit_net_profit * units, 2),
        "used_defaults": price_def or cogs_def,
    }


def summarize_metadata_costs(
    metadata: Optional[Mapping[str, Any]],
    *,
    default_price: float = DEFAULT_SALE_PRICE,
    default_cogs: float = DEFAULT_COGS,
    default_fee_percent: float = DEFAULT_MARKETPLACE_FEE_PERCENT,
    default_tax_percent: float = DEFAULT_TAX_PERCENT,
) -> Dict[str, Any]:
    """Aggregate per-SKU COGS and net margin estimates from dashboard metadata."""
    meta: Mapping[str, Any] = metadata if isinstance(metadata, Mapping) else {}
    mdef = meta.get("defaults") if isinstance(meta.get("defaults"), Mapping) else {}
    base_price, _ = _coerce_non_negative_float(mdef.get("sale_price", mdef.get("price", meta.get("default_price"))), default_price)
    base_cogs, _ = _coerce_non_negative_float(mdef.get("cogs", mdef.get("cost", meta.get("default_cogs"))), default_cogs)
    base_fee, _ = _coerce_non_negative_float(mdef.get("marketplace_fee_percent", mdef.get("fee_percent", meta.get("fee_percent"))), default_fee_percent)
    base_tax, _ = _coerce_non_negative_float(mdef.get("tax_percent", meta.get("tax_percent")), default_tax_percent)

    entries: Dict[str, Dict[str, Any]] = {}
    for source_name in ("sku_costs", "products"):
        raw = meta.get(source_name)
        pairs = raw.items() if isinstance(raw, Mapping) else ((v.get("sku") or v.get("filename"), v) for v in raw or [] if isinstance(v, Mapping))
        for key, val in pairs:
            if key and isinstance(val, Mapping):
                entries.setdefault(_derive_sku_from_key(str(val.get("sku") or key)), {**dict(val), "source_key": str(key)})
    for bucket in ("published", "approved", "top_sellers", "favorites"):
        for item in (meta.get(bucket) if isinstance(meta.get(bucket), list) else []):
            name = str(item or "").strip()
            if name:
                entries.setdefault(_derive_sku_from_key(name), {"source_key": name})

    items = [
        {
            **calculate_sku_economics(
                sku,
                sale_price=cfg.get("sale_price", cfg.get("price", cfg.get("preco"))),
                cogs=cfg.get("cogs", cfg.get("cost", cfg.get("production_cost"))),
                fee_percent=cfg.get("marketplace_fee_percent", cfg.get("fee_percent")),
                tax_percent=cfg.get("tax_percent"),
                quantity=cfg.get("quantity", cfg.get("units", 1)),
                default_price=base_price,
                default_cogs=base_cogs,
                default_fee_percent=base_fee,
                default_tax_percent=base_tax,
            ),
            "source_key": cfg["source_key"],
        }
        for sku, cfg in entries.items()
    ]
    total_revenue = round(sum(i["total_revenue"] for i in items), 2)
    total_net_profit = round(sum(i["total_net_profit"] for i in items), 2)
    return {
        "defaults": {"sale_price": round(base_price, 2), "cogs": round(base_cogs, 2), "marketplace_fee_percent": round(base_fee, 2), "tax_percent": round(base_tax, 2)},
        "summary": {
            "sku_count": len(items),
            "total_units": sum(i["quantity"] for i in items),
            "total_revenue": total_revenue,
            "total_cogs": round(sum(i["total_cogs"] for i in items), 2),
            "total_fees": round(sum(i["marketplace_fee"] * i["quantity"] for i in items), 2),
            "total_taxes": round(sum(i["taxes"] * i["quantity"] for i in items), 2),
            "total_net_profit": total_net_profit,
            "average_margin_percent": round((total_net_profit / total_revenue) * 100.0, 1) if total_revenue > 0 else 0.0,
        },
        "items": items,
    }


_COSTS_CSV_COLUMNS = (
    "sku", "source_key", "quantity", "sale_price", "cogs", "marketplace_fee",
    "taxes", "total_cost", "net_profit", "margin_percent",
    "total_revenue", "total_cogs", "total_net_profit", "used_defaults",
)


def _sanitize_csv_cell(value: Any) -> Any:
    """Neutralize spreadsheet formula triggers and embedded newlines in CSV text cells."""
    if not isinstance(value, str):
        return value
    cleaned = value.replace("\r", " ").replace("\n", " ")
    if cleaned.lstrip()[:1] in ("=", "+", "-", "@") or cleaned[:1] == "\t":
        return f"'{cleaned}"
    return cleaned


def export_costs_csv(
    metadata: Optional[Mapping[str, Any]],
    *,
    default_price: float = DEFAULT_SALE_PRICE,
    default_cogs: float = DEFAULT_COGS,
    default_fee_percent: float = DEFAULT_MARKETPLACE_FEE_PERCENT,
    default_tax_percent: float = DEFAULT_TAX_PERCENT,
) -> str:
    """Serialize per-SKU COGS, sale price, and estimated net margin to a sanitized CSV string."""
    report = summarize_metadata_costs(
        metadata,
        default_price=default_price,
        default_cogs=default_cogs,
        default_fee_percent=default_fee_percent,
        default_tax_percent=default_tax_percent,
    )
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(_COSTS_CSV_COLUMNS)
    for item in report["items"]:
        writer.writerow([_sanitize_csv_cell(item.get(col)) for col in _COSTS_CSV_COLUMNS])
    return buf.getvalue()


def get_connector(name: Optional[str] = None, **kwargs: Any) -> MarketplaceConnector:
    """Instantiate a registered MarketplaceConnector by name or MARKETPLACE_CONNECTOR env."""
    raw = name if name is not None else os.getenv("MARKETPLACE_CONNECTOR", "printful")
    key = str(raw or "").strip().lower()
    if key not in _CONNECTOR_REGISTRY:
        available = ", ".join(list_connectors())
        raise ValueError(f"unknown marketplace connector '{key}' (available: {available})")
    return _CONNECTOR_REGISTRY[key](**kwargs)


def validate_printfile_spec(
    url: str,
    width_px: Optional[int] = None,
    height_px: Optional[int] = None,
    min_dpi: int = 150,
) -> Dict[str, Any]:
    """Validate POD printfile HTTPS URL and minimum print resolution/dimensions."""
    clean_url = str(url or "").strip()
    parsed = urlparse(clean_url)
    if parsed.scheme.lower() != "https" or not parsed.netloc or any(c.isspace() for c in clean_url):
        raise ValueError("printfile url must be a valid https:// URL")
    dpi = int(min_dpi)
    if dpi < 150:
        raise ValueError("min_dpi must be >= 150")
    if (width_px is None) != (height_px is None):
        raise ValueError("width_px and height_px must be provided together")
    min_px = dpi * 10
    w = int(width_px) if width_px is not None else None
    h = int(height_px) if height_px is not None else None
    if w is not None and (w < min_px or h < min_px):
        raise ValueError(f"printfile dimensions {w}x{h} below minimum {min_px}px at {dpi} DPI")
    return {"url": clean_url, "width_px": w, "height_px": h, "min_dpi": dpi, "min_dimension_px": min_px, "valid": True}
