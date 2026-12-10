# Automação de Estampas

Autonomous print and apparel design automation pipeline with AI-assisted generation workflows, background removal, dashboard monitoring, and Docker support.

## Structure
- `agent/` — Automation agent and workflow orchestration
- `dashboard/` — Monitoring and management interface
- `workflows/` — ComfyUI / image generation workflows
- `docker-compose.yml` — Containerized service setup

## Setup
1. Copy `config.env.example` to `.env` and fill in your local credentials.
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Or run with Docker Compose:
   ```bash
   docker compose up -d
   ```
