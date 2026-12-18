# Prewise Lead Automation

A local-first, interview-friendly MVP for capturing, qualifying, scoring, storing, and safely routing inbound leads. External messaging is simulated only.

## Quick start

Requires Python 3.11+. From this folder:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn backend.main:app --reload --env-file .env
```

Open `http://127.0.0.1:8000/docs`. In another terminal, start the dashboard:

```powershell
python -m streamlit run frontend/dashboard.py
```

The default `LLM_PROVIDER=local` uses deterministic rules with no paid calls. To enable OpenAI structured qualification, set `LLM_PROVIDER=openai` and `OPENAI_API_KEY` in `.env`; an absent key falls back to local. Scoring and safety routing retain deterministic guardrails. External messaging and booking are simulated. Do not use this demo to send real messages.

## API examples

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/leads/website -ContentType 'application/json' -Headers @{'Idempotency-Key'='demo-1'} -Body '{"name":"Asha Rao","email":"asha@example.com","message":"We need a website redesign this month. Budget $12000. I am the founder."}'
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/leads/instagram -ContentType 'application/json' -Body '{"username":"asha_founder","text":"Hi, need ecommerce site, budget 12000, this month"}'
```

Endpoints: `POST /leads/website`, `POST /leads/instagram`, `GET /leads`, `GET /leads/{id}`, `PATCH /leads/{id}/status`, `GET /errors`, `GET /health`. SQLite is created at `database/leads.db`.

## Evaluation and tests

```powershell
python -m evaluation.run_evaluation
python -m pytest -q
```

The harness runs two versioned prompt strategies on the same 30 synthetic examples and writes the actual metrics to `docs/evaluation_report.md` and raw details to `evaluation/results.json`. It reports limitations as well as metrics; scores do not establish production performance.

## Architecture

```mermaid
flowchart LR
  I[Instagram webhook] --> N[Normalize]
  W[Website form] --> N
  N --> D{Idempotency / dedupe}
  D --> Q[Qualification provider]
  Q --> S[Schema validation and repair]
  S --> R[Rules guarded scoring]
  R --> A[Safe action router]
  A --> DB[(SQLite CRM and activity log)]
  DB --> F[FastAPI]
  DB --> UI[Streamlit dashboard]
```

See `docs/api.md`, `docs/architecture.md`, `docs/scoring_rubric.md`, `docs/mini_prd.md`, and `docs/engineering_reflection.md`. Remote LLM integration, authentication, and production deployment hardening remain limitations.
