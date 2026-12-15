# Automação de Estampas — English Technical Overview

Autonomous Print-on-Demand (POD) apparel pipeline connecting trend discovery, generative artwork preparation, 300 DPI print formatting, mockup composition, marketplace publishing, and WhatsApp order notifications.

## POD Architecture

```text
TrendsAnalyzer ──▶ HybridImageGenerator ──▶ PrecisionCutout / 300 DPI Export
                                                     │
                                                     ▼
WhatsApp / n8n ◀── CommerceSync / MarketplaceConnector ◀── ProductBuilder + MockupEngine
                                                     │
                                                     ▼
                                            dashboard/server.py
```

- **`agent/trends_analyzer.py`**: Scores niche demand and synthesizes apparel design theses.
- **`agent/image_generator.py`**: Generates artwork via local ComfyUI (`127.0.0.1:8188`), Gemini/Imagen, or Pollinations fallback, with a Pillow RGBA contingency canvas when offline.
- **`agent/precision_cutout.py` & `agent/mockup_engine.py`**: Performs background removal (`rembg`) and places 300 DPI prints onto apparel templates (`assets/templates/` -> `assets/outputs/`).
- **`agent/product_builder.py`**: Generates size grids (`P` through `XGG`), NCM `6109.10.00` metadata, and unit-margin calculations.
- **`agent/marketplace_connector.py`**: Plugin interface (`MarketplaceConnector` ABC + `MarketplaceConnectorProtocol`) with registry factory (`get_connector`, `register_connector`, `list_connectors`) and offline `PrintfulStubConnector` / `ShopifyStubConnector`.
- **`agent/commerce_sync.py`**: ERP Bling v3 & Evolution API WhatsApp sync with deterministic idempotency keys and HTTP `429` exponential backoff.
- **`dashboard/server.py` & `docker-compose.yml`**: Local HTTP dashboard API plus containerized Redis, Evolution API, and n8n workflow services.

## Zero-GPU Mock CI Mode

The GitHub Actions workflow (`.github/workflows/ci.yml`) runs on standard CPU-only `ubuntu-latest` runners with zero GPU or external credentials:

- Installs lightweight test dependencies (`pillow`, `numpy`, `requests`, `python-dotenv`, `pytrends`, `pytest`) without `rembg`/ONNX/Playwright GPU stacks.
- Exercises `dashboard/server.py` against `tmp_path` fixtures, `CommerceSync` against monkeypatched `requests.post`, and `MarketplaceConnector` stubs (`PrintfulStubConnector`, `ShopifyStubConnector`) completely offline.
- When live credentials (`BLING_API_KEY`, `EVOLUTION_API_KEY`, `PRINTFUL_API_KEY`, `SHOPIFY_ACCESS_TOKEN`) are unset, connectors operate in deterministic `simulated=True` sandbox mode.

Run locally:

```bash
python -m pytest -q
```

## Estimated Unit & API Cost Breakdown

Unit economics below reflect `ProductBuilder` defaults (`agent/product_builder.py`, in BRL) plus optional API infrastructure estimates:

| Component | Baseline Estimate | Notes |
| --- | --- | --- |
| POD Blank + DTG Print | R$ 42.00 / shirt | `ProductBuilder(default_cost=42.0)` |
| Marketplace Fee (14%) | R$ 13.99 / shirt | On R$ 99.90 sale price |
| Estimated Tax (~4%) | R$ 4.00 / shirt | Simples Nacional baseline |
| **Estimated Net Profit** | **R$ 39.91 / shirt (~40.0%)** | Before shipping/ad spend |
| AI Image Generation | $0.00 – $0.05 / design | $0 via local ComfyUI / Pollinations; optional paid APIs |
| Messaging & Orchestration | $0 software license | Self-hosted Evolution API + n8n + Redis (`docker-compose.yml`) |
| Marketplace / ERP APIs | $0 per-call fee | Standard REST access on active merchant plans |

*Figures are illustrative planning baselines; adjust `default_cost` and `shopee_fee_percent` in `ProductBuilder` for your fulfillment partner.*
