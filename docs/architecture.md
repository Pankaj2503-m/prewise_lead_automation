# Architecture and workflow

The system is split into transport (`backend/main.py`), qualification (`agents/qualifier.py`), policy routing (`agents/actions.py`), persistence (`backend/database.py`), and presentation (`frontend/dashboard.py`). Both source endpoints normalize into the same text plus supplied contact fields. A stable identity and idempotency key prevent duplicate inserts. The local qualifier extracts fields and assigns a transparent rubric score. The action router checks opt-out, sensitive content, and confidence before simulating an action. SQLite stores the lead, masked raw text, and append-only activity entries.

```mermaid
sequenceDiagram
  participant Source as Website / Instagram
  participant API as FastAPI
  participant Q as Qualifier
  participant P as Policy router
  participant DB as SQLite
  Source->>API: source payload + idempotency key
  API->>API: normalize, dedupe
  API->>Q: text and available fields
  Q-->>API: validated fields, score, confidence
  API->>P: qualification result
  P-->>API: simulated route
  API->>DB: lead + activity
  API-->>Source: lead result
```

## Reliability boundary

The current implementation defaults to deterministic local qualification. Set `LLM_PROVIDER=openai` with `OPENAI_API_KEY` to enable structured JSON extraction through the OpenAI chat completions API; without a key it falls back to local. The provider has a bounded timeout. `agents/service.py` validates structured output and makes one bounded regenerate/repair retry. Scoring and safety signals are guarded by the deterministic local rubric. Qualification and storage errors are logged without lead text and persisted in the SQLite error queue where possible. All actions remain simulations.
