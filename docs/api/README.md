# Gateway HTTP API Reference

The `lagrantic` gateway exposes an OpenAI-compatible HTTP API on port `8000` (interactive Swagger UI at `/docs` and ReDoc at `/redoc` on any running gateway).

All endpoints except `GET /health` require `Authorization: Bearer <key>`.

## Core & Chat

| Method | Path | Scope | Description |
| --- | --- | --- | --- |
| `GET` | `/health` | — | Node name, roles, tier availability, and memory stats. |
| `GET` | `/v1/models` | `models` | Active tiers and `auto`. |
| `POST` | `/v1/chat/completions` | `models` | OpenAI-compatible chat (`stream: true` supported). |

**Request Headers:** `X-Session-Id`, `X-Memory: off`, `X-Job`, `X-Budget-USD`.  
**Response Headers:** `X-Gateway-Node`, `X-Gateway-Tier-Name`, `X-Gateway-Tier`, `X-Gateway-Model`, `X-Gateway-Session`, `X-Gateway-Attempts`, `X-Gateway-Budget` (`ok` | `downgraded` | `blocked`).

## Graph Memory & Hooks

| Method | Path | Scope | Description |
| --- | --- | --- | --- |
| `POST` | `/v1/memory/context` | `memory:read` | Fetch recent, important, and FTS5-matched nodes. |
| `POST` | `/v1/memory/events` | `memory:write` | Record a node (`decision`, `fact`, `note`, `user`, `assistant`). |
| `POST` | `/v1/memory/forget` | `memory:delete` | Soft-delete matching nodes (`dry_run: true` by default). |
| `GET` | `/v1/memory/sessions` | `memory:read` | List memory sessions. |
| `GET` | `/v1/memory/sessions/{id}` | `memory:read` | Inspect nodes and edges for a session. |
| `POST` | `/v1/hooks/{tool}/{event}` | `memory:read` / `write` | Native hook adapter for Cursor, Claude Code, Codex, and Antigravity. |
| `*` | `/mcp/` | `models` / `memory:*` | Streamable HTTP MCP server (`ask`, `memory_search`, `memory_record`, `list_nodes`). |

## Admin (`admin` scope required)

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/admin/usage?by=tier\|key\|job\|day&days=1` | Usage and spend report. |
| `GET` | `/admin/budget[?key=NAME]` | Gateway-wide or per-key daily budget, spend, and `reserved_usd`. |
| `PUT` / `DELETE` | `/admin/budget` | Set or reset gateway-wide daily budget live. |
| `PUT` | `/admin/keys/{name}/budget` | Set or clear a key's own daily budget. |
| `GET` | `/admin/models` | List all tiers, order, prices, `in_flight`, and availability. |
| `POST` | `/admin/models` | Add a new runtime tier without restarting. |
| `PATCH` | `/admin/models/{name}` | Update tier fields (`enabled`, `model`, `timeout`, `price_in/out`, `max_concurrency`, `queue_wait`). |
| `DELETE` | `/admin/models/{name}[?remove=true]` | Reset overrides or remove a runtime-added tier. |
| `PUT` / `DELETE` | `/admin/models/order` | Reorder tiers or reset order. |
| `POST` | `/admin/models/{name}/test` | Probe a single tier directly. |
| `GET` | `/admin/keys` | List API keys (name, prefix, scopes, status). |
| `POST` | `/admin/keys` | Create an API key (`name`, `scopes`, `expires_days`). |
| `DELETE` | `/admin/keys/{name}` | Revoke an active API key. |
| `GET` | `/admin/audit?hours=24&limit=100` | Query recent gateway/admin audit log entries. |
| `GET` | `/admin/backups` | Backup schedule status and SQLite backup file list. |
| `POST` | `/admin/backups` | Take an immediate online SQLite backup snapshot (WAL-safe, gzipped, integrity-verified). |
| `GET` | `/admin/jobs` | List scheduled Hermes jobs with next-run timestamp and latest execution status. |
| `POST` | `/admin/jobs` | Create a recurring (`cron`/`interval`) or manual multi-step job (`llm`, `http_get`, `health`, `gh_safe`). |
| `PATCH` | `/admin/jobs/{job_id}` | Update job schedule, steps, enabled flag, timeout, retries, or Telegram notifications. |
| `DELETE` | `/admin/jobs/{job_id}` | Delete a job and its run history. |
| `POST` | `/admin/jobs/{job_id}/run` | Trigger an immediate manual run of a job and return its execution record. |
| `GET` | `/admin/jobs/runs` | List recent job run history (`?job_id=...&status=waiting_input&limit=50`). |
| `POST` | `/admin/jobs/runs/{run_id}/resume` | Approve/reply to resume a `waiting_input` job run (atomic lock; returns 409 if already resolved). |
| `POST` | `/admin/jobs/runs/{run_id}/cancel` | Reject/cancel a paused `waiting_input` job run. |
