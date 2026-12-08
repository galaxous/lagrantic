# Scenario 1: Central Cloud VPS Gateway

Set up a lightweight Linux VPS (e.g., 2 GB+ RAM) with the `gateway`-only role as your central memory store and cloud fallback router.

## 1. System Packages & Tailscale

```bash
sudo apt-get update && sudo apt-get install -y python3-venv sqlite3
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
```

## 2. Firewall (Tailscale-Only Access)

```bash
sudo ufw allow in on tailscale0 to any port 8000 proto tcp
sudo ufw deny 8000/tcp
```

## 3. Install `lagrantic` & Configure Gateway

```bash
curl -fsSL https://github.com/galaxous/lagrantic/releases/latest/download/install.sh | sh -s -- --role gateway
lagrant setup --name central-gateway --roles gateway --host 0.0.0.0 --no-pull
sudo loginctl enable-linger "$USER"
systemctl --user restart magent-gateway
```

## 4. Cloud Provider Keys & Verification

Add your provider keys (`GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`) to `~/.config/middle-agentic/.env` (`chmod 600`), then verify:

```bash
systemctl --user restart magent-gateway
lagrant health
```
