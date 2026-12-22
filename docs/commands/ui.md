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

### Cloudflare DNS-only & Tailscale MagicDNS

When exposing `lagrantic-ui` only over Tailscale:

- **Cloudflare DNS (DNS only / grey cloud):** Create an `A` record for your subdomain (e.g., `lagrantic.example.com`) pointing to your server's `<TAILSCALE_IP>`, and set the proxy status to **DNS only (grey cloud)**. Do not enable the orange cloud (Proxied), because Cloudflare cannot reach private `100.64.0.0/10` Tailscale addresses.
- **Find your Tailscale IP:** Run `tailscale ip -4` on the server to get the value for `--tailscale-ip` and the DNS `A` record.
- **Tailscale MagicDNS:** Devices connected to the same tailnet can also reach the host directly by its MagicDNS name (`http://<machine-name>.<tailnet>.ts.net:4178`), or via the custom subdomain once the DNS-only record and `nginx` config are in place.
- **HTTPS note:** `certbot --nginx` (`--https`) uses HTTP-01 validation on port `80` and requires `--public`. For Tailscale-only setups, use plain HTTP over the encrypted WireGuard tunnel (or configure DNS-01 / `tailscale cert` separately).

## UI Pages

- **Dashboard (`/`):** Gateway health, ready model count, daily budget progress, memory stats, and model chain status.
- **Models (`/models`):** Enable/disable tiers, reorder routing chain, edit live overrides (`PATCH /admin/models/{name}`), run live probe tests, add/remove runtime models, or reset overrides.
- **Usage (`/usage`):** Interactive trend/distribution chart (requests, tokens, cost) and table breakdown by model, key, job, or day, plus gateway-wide daily budget settings.
- **Memory (`/memory`):** Context hit-rate stats, semantic/context search (`POST /v1/memory/context`), manual `decision`/`fact`/`note` creation (`POST /v1/memory/events`), session graph viewer with role filter, and per-node or full-session soft-delete (`POST /v1/memory/forget`).
- **Keys (`/keys`):** List, create (with scopes and expiry), revoke API keys, and set per-key daily USD budgets.
- **Chat (`/chat`):** Live SSE-streaming test console against the gateway (`POST /v1/chat/completions`) with Markdown & copyable code blocks, stop/cancel, model selection, browser `localStorage` chat history, an optional **Retain in DB** toggle, and a **Gateway Session Picker** to attach and continue `telegram:*`, `job:*`, or `project:*` sessions.
- **Hermes Jobs (`/jobs`):** Manage recurring (`cron`/`interval`) and manual multi-step jobs (`llm`, `health`, `http_get`, `gh_safe`, `wait_input` with `{{prev}}` chaining), trigger immediate runs, approve/reply/reject `waiting_input` gates from either Web UI or Telegram (`/pending`, `/approve`, `/reply`, `/reject`, 24h expiry), inspect step logs & Markdown outputs, and jump straight into `/chat` on `job:<name>` to continue interactively.
- **Audit (`/audit`):** Filterable timeline of gateway and admin requests (`GET /admin/audit`).
- **Backups (`/backups`):** SQLite backup schedule status, backup file list (`GET /admin/backups`), and one-click manual backup trigger (`POST /admin/backups`).
- **Settings (`/settings`):** Gateway node info, dark/light theme toggle, **EN / TR** language selector (also available in the top bar), and auth status.
