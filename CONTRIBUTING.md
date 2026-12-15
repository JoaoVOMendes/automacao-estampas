# Contributing to Automação de Estampas

Thank you for your interest in contributing!

## Setup

1. Clone the repository and create a Python virtual environment (`>=3.11`):
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt pytest
   ```
3. Copy `config.env.example` to `.env` for local runs (never commit `.env` or secrets).

## Running Tests

Run the offline/CPU test suite before opening a PR:

```bash
python -m pytest -q
```

## Pull Request Workflow

1. Branch from `main` using a descriptive branch name (e.g., `feat/my-change` or `fix/issue-name`).
2. Keep changes focused and minimal; avoid committing generated media (`assets/outputs/*.png`) or credentials.
3. Ensure `python -m pytest -q` passes with zero failures.
4. Open a pull request targeting `main` with a brief summary of what changed and how it was tested.
