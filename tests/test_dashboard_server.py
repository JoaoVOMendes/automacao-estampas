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
