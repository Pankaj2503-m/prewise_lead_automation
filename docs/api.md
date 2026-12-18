# API reference

Run with `python -m uvicorn backend.main:app --reload`; interactive OpenAPI docs are served at `/docs`.

## Capture

`POST /leads/website` JSON: `name?`, `email?`, `phone?`, `company?`, `message` (required), `form_id?`. Supports `Idempotency-Key` header or `form_id`.

`POST /leads/instagram` JSON: `username` and `text` (required), `message_id?`. Supports `Idempotency-Key` header or `message_id`.

Both return the common lead record, including `id`, `source`, normalized `fields`, `score`, `tier`, `reason`, `confidence`, `status`, and timestamps. Repeated idempotency keys return the existing lead. Email and phone identity matches deduplicate across sources.

## Read and update

- `GET /health`: service status.
- `GET /leads`: newest first list.
- `GET /leads/{lead_id}`: lead plus activity history; 404 if absent.
- `GET /errors`: unresolved qualification/database processing errors.
- `PATCH /leads/{lead_id}/status?new_status=...`: manually transition state; invalid transitions return 409.

Status updates are append-recorded in activity. Opt-outs are terminal. The API has no authentication and should be used only on a trusted local machine for this demo.
