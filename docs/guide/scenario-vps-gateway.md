# Senaryo 1: Merkezi Cloud VPS Gateway Kurulumu

Düşük RAM'li (ör. 2 GB+) bir Linux VPS'i yalnızca `gateway` rolüyle merkezi hafıza ve bulut fallback yönlendiricisi olarak kurma adımları.

## 1. Sistem Paketleri ve Tailscale

```bash
sudo apt-get update && sudo apt-get install -y python3-venv sqlite3
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
```

## 2. Firewall (Yalnızca Tailscale'e Açık)

```bash
sudo ufw allow in on tailscale0 to any port 8000 proto tcp
sudo ufw deny 8000/tcp
```

## 3. `lagrantic` Kurulumu ve Gateway Yapılandırması

```bash
curl -fsSL https://github.com/galaxous/middle-agentic/releases/latest/download/install.sh | sh -s -- --role gateway
lagrant setup --name central-gateway --roles gateway --host 0.0.0.0 --no-pull
sudo loginctl enable-linger "$USER"
systemctl --user restart magent-gateway
```

## 4. Bulut Anahtarları ve Doğrulama

`~/.config/middle-agentic/.env` (`chmod 600`) içine sağlayıcı anahtarlarını (`GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`) ekleyip doğrulayın:

```bash
systemctl --user restart magent-gateway
lagrant health
```
