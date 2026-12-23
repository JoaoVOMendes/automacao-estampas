import pytest

from agent.marketplace_connector import (
    MarketplaceConnector,
    MarketplaceConnectorProtocol,
    PrintfulStubConnector,
    ShopifyStubConnector,
    export_costs_csv,
    get_connector,
    list_connectors,
    register_connector,
    validate_printfile_spec,
)


def test_registry_lists_and_builds_builtin_connectors(monkeypatch):
    assert "printful" in list_connectors()
    assert "shopify" in list_connectors()

    monkeypatch.delenv("MARKETPLACE_CONNECTOR", raising=False)
    default_conn = get_connector()
    assert isinstance(default_conn, PrintfulStubConnector)
    assert isinstance(default_conn, MarketplaceConnector)
    assert isinstance(default_conn, MarketplaceConnectorProtocol)
    assert default_conn.provider_name == "printful"

    monkeypatch.setenv("MARKETPLACE_CONNECTOR", "  SHOPIFY ")
    shopify_conn = get_connector()
    assert isinstance(shopify_conn, ShopifyStubConnector)
    assert shopify_conn.provider_name == "shopify"


def test_registry_rejects_unknown_connector_and_supports_custom_plugin(monkeypatch):
    import agent.marketplace_connector as mc

    with pytest.raises(ValueError, match="unknown marketplace connector"):
        get_connector("nonexistent")

    class CustomStub(MarketplaceConnector):
        provider_name = "custom_pod"

        def publish_product(self, product, *, idempotency_key=None):
            return {"provider": self.provider_name, "sku": product["sku"], "status": "published"}

        def get_order_status(self, external_order_id):
            return {"provider": self.provider_name, "external_order_id": external_order_id, "status": "ok"}

        def sync_inventory(self, sku, quantity):
            return {"provider": self.provider_name, "sku": sku, "quantity": quantity}

    monkeypatch.setattr(mc, "_CONNECTOR_REGISTRY", dict(mc._CONNECTOR_REGISTRY))
    register_connector("custom_pod", CustomStub, overwrite=True)
    with pytest.raises(ValueError, match="already registered"):
        register_connector("custom_pod", CustomStub, overwrite=False)

    plugin = get_connector("custom_pod")
    assert plugin.provider_name == "custom_pod"
    assert plugin.sync_inventory("SKU-1", 5)["quantity"] == 5


@pytest.mark.parametrize("provider,prefix", [("printful", "pf-sync"), ("shopify", "sh-prod")])
def test_stub_connectors_publish_idempotency_and_operations(provider, prefix):
    conn = get_connector(provider)
    first = conn.publish_product(
        {"sku": "TSHIRT-01", "title": "Cyber Kitsune Tee", "price": 109.90},
        idempotency_key="job-001",
    )
    replay = conn.publish_product(
        {"sku": "TSHIRT-01", "title": "Cyber Kitsune Tee", "price": 109.90},
        idempotency_key="job-001",
    )

    assert first["provider"] == provider
    assert first["simulated"] is True
    assert first["external_product_id"] == f"{prefix}-TSHIRT-01"
    assert replay["idempotent_replay"] is True
    assert replay["external_product_id"] == first["external_product_id"]

    order = conn.get_order_status("ORD-900")
    assert order["provider"] == provider
    assert order["external_order_id"] == "ORD-900"
    assert order["simulated"] is True

    stock = conn.sync_inventory("TSHIRT-01", 25)
    assert stock["provider"] == provider
    assert stock["sku"] == "TSHIRT-01"
    assert stock["quantity"] == 25


def test_stub_connectors_validate_inputs():
    conn = PrintfulStubConnector()
    with pytest.raises(ValueError, match="sku"):
        conn.publish_product({"title": "Missing SKU"})
    with pytest.raises(ValueError, match="title"):
        conn.publish_product({"sku": "SKU-ONLY"})
    with pytest.raises(ValueError, match="external_order_id"):
        conn.get_order_status("   ")
    with pytest.raises(ValueError, match="quantity"):
        conn.sync_inventory("SKU-1", -1)


def test_export_costs_csv_includes_margins_and_sanitizes_formulas():
    import csv, io

    assert export_costs_csv(None).splitlines()[0].startswith("sku,source_key,quantity,sale_price,cogs,")
    csv_text = export_costs_csv({
        "sku_costs": {
            "=CMD('calc')\r\nline2": {"sku": "=BAD_SKU", "sale_price": 100.0, "cogs": 40.0, "quantity": 2},
            " +SUM(1,2)": {"sku": "-NEG", "sale_price": 50.0, "cogs": 20.0},
            "\tTAB": {"sku": "@AT", "sale_price": 80.0, "cogs": 30.0},
        }
    })
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    assert len(rows) == 3
    assert (rows[0]["sku"], rows[0]["source_key"]) == ("'=BAD_SKU", "'=CMD('calc')  line2")
    assert (rows[0]["cogs"], rows[0]["sale_price"], rows[0]["net_profit"], rows[0]["margin_percent"]) == ("40.0", "100.0", "42.0", "42.0")
    assert (rows[1]["sku"], rows[1]["source_key"]) == ("'-NEG", "' +SUM(1,2)")
    assert (rows[2]["sku"], rows[2]["source_key"]) == ("'@AT", "'\tTAB")


def test_validate_printfile_spec_checks_https_and_pod_dimensions():
    ok = validate_printfile_spec(" https://cdn.example.com/art.png ", 1800, 2400)
    assert ok == {"url": "https://cdn.example.com/art.png", "width_px": 1800, "height_px": 2400, "min_dpi": 150, "min_dimension_px": 1500, "valid": True}
    assert validate_printfile_spec("https://cdn.example.com/art.png")["width_px"] is None
    for args in [("http://cdn.example.com/art.png",), ("https://",), ("https://cdn.example.com/a.png", 1200, 1800), ("https://cdn.example.com/a.png", 1800, None), ("https://cdn.example.com/a.png", 1800, 1800, 72)]:
        with pytest.raises(ValueError):
            validate_printfile_spec(*args)
