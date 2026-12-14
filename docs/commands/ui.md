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
