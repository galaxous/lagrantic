# Web & Desktop UI

Lagrantic includes a lightweight Rust web server (`lagrantic-ui`, built with Axum and Nuxt 3 + Naive UI) and a native desktop wrapper (`lagrantic-desktop`).

## Running Locally

```bash
# Web UI (default: http://127.0.0.1:4178)
lagrantic-ui

# Desktop window
lagrantic-desktop
```

The UI server reads `LAGRANTIC_GATEWAY_URL` / `MAGENT_URL` (env, `.env`, or `config.yaml`) and `LAGRANTIC_API_KEY` / `MAGENT_API_KEY` (or macOS Keychain `gateway-api-key`) on the server side so credentials never reach the browser.

## Authentication (Central / Server Mode)

Set `LAGRANTIC_UI_PASSWORD` (or `LAGRANTIC_UI_TOKEN`) to require a login screen backed by an `HttpOnly` session cookie (`lagrantic_session`).

## Subdomain Setup (`lagrant ui-domain`)

Expose `lagrantic-ui` behind `nginx` without a port:

```bash
# Tailscale-only (requires your Tailscale IP)
sudo lagrant ui-domain lagrantic.example.com --tailscale-ip <TAILSCALE_IP>

# Public with Let's Encrypt HTTPS
sudo lagrant ui-domain lagrantic.example.com --public --https
```

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--tailscale-ip` | — | Tailscale IP to bind (required unless `--public` is set) |
| `--port` | `4178` | Upstream `lagrantic-ui` port |
| `--public` | `false` | Listen on all interfaces (`80`) |
| `--https` | `false` | Run `certbot --nginx` after configuring |

## UI Pages

- **Dashboard (`/`):** Gateway health, ready model count, daily budget progress, memory stats, and model chain status.
- **Models (`/models`):** Enable/disable tiers, reorder routing chain, run live probe tests, add runtime models, or reset overrides.
- **Usage (`/usage`):** Request, token, and cost breakdowns by model, key, job, or day, plus gateway-wide daily budget settings.
- **Memory (`/memory`):** Context hit-rate stats, semantic/context search (`POST /v1/memory/context`), session graph viewer, and session deletion (`POST /v1/memory/forget`).
- **Keys (`/keys`):** List, create (with scopes and expiry), revoke API keys, and set per-key daily USD budgets.
- **Chat (`/chat`):** Live test console against the gateway (`POST /v1/chat/completions`) with model selection, browser `localStorage` chat history, and an optional **Retain in DB** toggle (`POST /v1/memory/events`).
- **Audit (`/audit`):** Filterable timeline of gateway and admin requests (`GET /admin/audit`).
- **Backups (`/backups`):** SQLite backup schedule status and backup file list (`GET /admin/backups`).
- **Settings (`/settings`):** Gateway node info, dark/light theme toggle, and auth status.
