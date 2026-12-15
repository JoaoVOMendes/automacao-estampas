"""Plugin interface and stub connectors for Print-on-Demand marketplaces."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, Mapping, Optional, Protocol, runtime_checkable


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


def get_connector(name: Optional[str] = None, **kwargs: Any) -> MarketplaceConnector:
    """Instantiate a registered MarketplaceConnector by name or MARKETPLACE_CONNECTOR env."""
    raw = name if name is not None else os.getenv("MARKETPLACE_CONNECTOR", "printful")
    key = str(raw or "").strip().lower()
    if key not in _CONNECTOR_REGISTRY:
        available = ", ".join(list_connectors())
        raise ValueError(f"unknown marketplace connector '{key}' (available: {available})")
    return _CONNECTOR_REGISTRY[key](**kwargs)
