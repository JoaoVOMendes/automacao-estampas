import base64
import csv
import hashlib
import hmac
import io
import json
import threading
from http.server import HTTPServer

import pytest
import requests

import dashboard.server as server_mod
from design_synthesizer import DesignSynthesizer
from product_builder import ProductBuilder
from trends_analyzer import TrendsAnalyzer


@pytest.fixture()
def dashboard_url(tmp_path, monkeypatch):
    outputs_dir = tmp_path / "outputs"
    outputs_dir.mkdir()
    (outputs_dir / "SAMPLE_300dpi.png").write_bytes(b"png-stub")
    meta_file = tmp_path / "metadata.json"

    monkeypatch.setattr(server_mod, "OUTPUTS_DIR", str(outputs_dir))
    monkeypatch.setattr(server_mod, "METADATA_FILE", str(meta_file))
    monkeypatch.setattr(server_mod, "WEBHOOK_IDEMPOTENCY_STORE", {})

    httpd = HTTPServer(("127.0.0.1", 0), server_mod.EstampasHandler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}", meta_file
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_health_endpoint(dashboard_url):
    base_url, _ = dashboard_url
    res = requests.get(f"{base_url}/api/health", timeout=5)
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "service": "automacao-estampas"}


def test_outputs_endpoint_reads_isolated_dir(dashboard_url):
    base_url, _ = dashboard_url
    res = requests.get(f"{base_url}/api/outputs", timeout=5)
    assert res.status_code == 200
    payload = res.json()
    assert len(payload["files"]) == 1
    assert payload["files"][0]["name"] == "SAMPLE_300dpi.png"


def test_products_approve_lifecycle_and_validation(dashboard_url):
    base_url, meta_file = dashboard_url

    ok = requests.post(
        f"{base_url}/api/products/approve",
        json={"filename": "SAMPLE_300dpi.png", "approved": True},
        timeout=5,
    )
    assert ok.status_code == 200
    assert ok.json() == {
        "success": True,
        "filename": "SAMPLE_300dpi.png",
        "approved": True,
        "approved_count": 1,
    }
    saved = json.loads(meta_file.read_text(encoding="utf-8"))
    assert saved["approved"] == ["SAMPLE_300dpi.png"]

    revoked = requests.post(
        f"{base_url}/api/products/approve",
        json={"filename": "SAMPLE_300dpi.png", "approved": False},
        timeout=5,
    )
    assert revoked.status_code == 200
    assert revoked.json()["approved_count"] == 0

    for bad_payload in [{}, {"filename": ""}, {"filename": "../secret.png"}]:
        bad = requests.post(f"{base_url}/api/products/approve", json=bad_payload, timeout=5)
        assert bad.status_code == 400


def test_toggle_favorite_isolated(dashboard_url):
    base_url, _ = dashboard_url
    res = requests.post(
        f"{base_url}/api/toggle-favorite",
        json={"filename": "SAMPLE_300dpi.png"},
        timeout=5,
    )
    assert res.status_code == 200
    assert res.json() == {"success": True, "isFavorite": True}


def test_trends_analyzer_trademark_and_thesis_offline():
    analyzer = TrendsAnalyzer()
    assert analyzer.check_trademark_infringement("camiseta da nike") is True
    assert analyzer.check_trademark_infringement("japanese samurai cyberpunk") is False

    thesis = analyzer.formulate_design_thesis({"term": "formula 1 grand prix vintage"})
    assert thesis["concept"]
    assert thesis["prompt"]
    assert DesignSynthesizer.synthesize("apollo lunar")["style"] == "minimal"


def test_product_builder_package_and_margins():
    builder = ProductBuilder(default_cost=40.0, shopee_fee_percent=14.0)
    pkg = builder.build_product_package(
        sku_base="TSHIRT-SAMURAI",
        title="Camiseta Samurai",
        sale_price=100.0,
    )
    assert pkg["sku_pai"] == "TSHIRT-SAMURAI"
    assert len(pkg["variacoes"]) == 5
    assert pkg["margens"]["net_profit"] == pytest.approx(42.0)


def test_costs_summary_endpoint_uses_explicit_and_safe_defaults(dashboard_url):
    base_url, meta_file = dashboard_url

    empty_res = requests.get(f"{base_url}/api/costs/summary", timeout=5)
    assert empty_res.status_code == 200
    empty_data = empty_res.json()
    assert empty_data["success"] is True
    assert empty_data["summary"]["sku_count"] == 0
    assert empty_data["summary"]["total_net_profit"] == 0.0

    meta_file.write_text(
        json.dumps({
            "published": ["SAMPLE_300dpi.png"],
            "favorites": [],
            "top_sellers": [],
            "sku_costs": {
                "TSHIRT-CUSTOM": {"sale_price": 120.0, "cogs": 45.0, "quantity": 2},
                "BAD_ENTRY_300dpi.png": {"sale_price": -10, "cogs": "invalid", "quantity": 1},
            },
        }),
        encoding="utf-8",
    )

    res = requests.get(f"{base_url}/api/costs/summary", timeout=5)
    assert res.status_code == 200
    payload = res.json()
    by_sku = {item["sku"]: item for item in payload["items"]}

    assert by_sku["TSHIRT-CUSTOM"]["used_defaults"] is False
    assert by_sku["TSHIRT-CUSTOM"]["net_profit"] == pytest.approx(53.4)
    assert by_sku["TSHIRT-CUSTOM"]["total_net_profit"] == pytest.approx(106.8)
    assert by_sku["TSHIRT-CUSTOM"]["margin_percent"] == pytest.approx(44.5)

    assert by_sku["TSHIRT-SAMPLE"]["used_defaults"] is True
    assert by_sku["TSHIRT-SAMPLE"]["cogs"] == pytest.approx(42.0)
    assert by_sku["TSHIRT-BAD"]["used_defaults"] is True
    assert by_sku["TSHIRT-BAD"]["sale_price"] == pytest.approx(99.9)
    assert payload["summary"]["sku_count"] == 3
    assert payload["summary"]["total_units"] == 4

    bad_q = requests.get(f"{base_url}/api/costs/summary?default_cogs=-5", timeout=5)
    assert bad_q.status_code == 400

    csv_res = requests.get(f"{base_url}/api/costs/export.csv", timeout=5)
    assert csv_res.status_code == 200
    assert csv_res.headers["Content-Type"] == "text/csv; charset=utf-8"
    assert 'filename="costs_export.csv"' in csv_res.headers.get("Content-Disposition", "")
    rows = {r["sku"]: r for r in csv.DictReader(io.StringIO(csv_res.text))}
    assert rows["TSHIRT-CUSTOM"]["cogs"] == "45.0"
    assert rows["TSHIRT-CUSTOM"]["sale_price"] == "120.0"
    assert rows["TSHIRT-CUSTOM"]["net_profit"] == "53.4"
    assert rows["TSHIRT-CUSTOM"]["margin_percent"] == "44.5"
    assert rows["TSHIRT-SAMPLE"]["used_defaults"] == "True"
    assert requests.get(f"{base_url}/api/costs/export.csv?default_cogs=-1", timeout=5).status_code == 400


def test_orders_webhook_hmac_and_idempotency(dashboard_url, monkeypatch):
    base_url, _ = dashboard_url
    secret = "whsec_unit_test_secret"
    monkeypatch.setenv("SHOPIFY_WEBHOOK_SECRET", secret)
    monkeypatch.delenv("BLING_API_KEY", raising=False)
    monkeypatch.delenv("EVOLUTION_API_KEY", raising=False)

    payload = {
        "id": 90210,
        "fulfillment_status": "fulfilled",
        "line_items": [{"sku": "TSHIRT-RONIN", "title": "Camiseta Ronin", "price": "119.90"}],
    }
    raw_body = json.dumps(payload).encode("utf-8")
    sig = base64.b64encode(hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).digest()).decode("ascii")

    missing_sig = requests.post(f"{base_url}/api/webhooks/orders", data=raw_body, timeout=5)
    assert missing_sig.status_code == 401

    bad_sig = requests.post(
        f"{base_url}/api/webhooks/orders",
        data=raw_body,
        headers={"X-Shopify-Hmac-Sha256": "wrong-signature"},
        timeout=5,
    )
    assert bad_sig.status_code == 401

    first = requests.post(
        f"{base_url}/api/webhooks/orders",
        data=raw_body,
        headers={"X-Shopify-Hmac-Sha256": sig, "X-Shopify-Webhook-Id": "wh-evt-90210"},
        timeout=5,
    )
    assert first.status_code == 200
    first_data = first.json()
    assert first_data["success"] is True
    assert first_data["order_id"] == "90210"
    assert first_data["sku"] == "TSHIRT-RONIN"
    assert "idempotent_replay" not in first_data

    replay = requests.post(
        f"{base_url}/api/webhooks/orders",
        data=raw_body,
        headers={"X-Shopify-Hmac-Sha256": sig, "X-Shopify-Webhook-Id": "wh-evt-90210"},
        timeout=5,
    )
    assert replay.status_code == 200
    assert replay.json()["idempotent_replay"] is True

    bad_body = b"{}"
    bad_body_sig = base64.b64encode(hmac.new(secret.encode("utf-8"), bad_body, hashlib.sha256).digest()).decode("ascii")
    missing_id = requests.post(
        f"{base_url}/api/webhooks/orders",
        data=bad_body,
        headers={"X-Shopify-Hmac-Sha256": bad_body_sig},
        timeout=5,
    )
    assert missing_id.status_code == 400


def test_products_queue_filter_and_reject_lifecycle(dashboard_url, tmp_path):
    base_url, meta_file = dashboard_url
    outputs_dir = tmp_path / "outputs"
    (outputs_dir / "SECOND_300dpi.png").write_bytes(b"png-stub-2")
    (outputs_dir / "THIRD_300dpi.png").write_bytes(b"png-stub-3")

    assert requests.post(
        f"{base_url}/api/products/approve",
        json={"filename": "SAMPLE_300dpi.png", "approved": True},
        timeout=5,
    ).status_code == 200

    rej = requests.post(
        f"{base_url}/api/products/reject",
        json={"filename": "SECOND_300dpi.png", "reason": "  Baixo contraste na estampa  "},
        timeout=5,
    )
    assert rej.status_code == 200
    assert rej.json() == {
        "success": True,
        "filename": "SECOND_300dpi.png",
        "status": "rejected",
        "reason": "Baixo contraste na estampa",
        "rejected_count": 1,
    }

    saved = json.loads(meta_file.read_text(encoding="utf-8"))
    assert saved["rejected"] == {"SECOND_300dpi.png": {"reason": "Baixo contraste na estampa"}}

    q_all = requests.get(f"{base_url}/api/products/queue", timeout=5)
    assert q_all.status_code == 200
    assert q_all.json()["counts"] == {"pending": 1, "approved": 1, "rejected": 1, "total": 3}

    q_pending = requests.get(f"{base_url}/api/products/queue?status=pending", timeout=5).json()
    assert [i["filename"] for i in q_pending["items"]] == ["THIRD_300dpi.png"]

    q_approved = requests.get(f"{base_url}/api/products/queue?status=approved", timeout=5).json()
    assert [i["filename"] for i in q_approved["items"]] == ["SAMPLE_300dpi.png"]

    q_rejected = requests.get(f"{base_url}/api/products/queue?status=rejected", timeout=5).json()
    assert q_rejected["items"][0]["filename"] == "SECOND_300dpi.png"
    assert q_rejected["items"][0]["reason"] == "Baixo contraste na estampa"

    assert requests.post(
        f"{base_url}/api/products/approve",
        json={"filename": "SECOND_300dpi.png", "approved": True},
        timeout=5,
    ).status_code == 200
    q_rej_after = requests.get(f"{base_url}/api/products/queue?status=rejected", timeout=5).json()
    assert q_rej_after["items"] == []

    assert requests.get(f"{base_url}/api/products/queue?status=unknown", timeout=5).status_code == 400
    for bad in [{}, {"filename": "THIRD_300dpi.png"}, {"filename": "THIRD_300dpi.png", "reason": "  "}, {"filename": "../x.png", "reason": "bad"}]:
        assert requests.post(f"{base_url}/api/products/reject", json=bad, timeout=5).status_code == 400
