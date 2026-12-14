# CLI Reference (`lagrant`)

The primary CLI command is `lagrant`; `magent` is supported as a backward-compatible alias.

## Core Commands

```bash
lagrant nodes                                  # Discover Tailscale and configured peer nodes
lagrant health [--node <name>]                 # Show gateway health and tier status
lagrant ask "Explain this error" [--stream]    # Send a prompt through the fallback chain
lagrant usage [--by tier|key|job|day] [--days N]
lagrant budget [set --daily 1.0 --on-exceed downgrade | reset]
```

## Model Chain Management

```bash
lagrant models                                 # List tiers, order, prices, and availability
lagrant models add <name> --runtime ollama --model qwen2.5:14b --api-base http://worker:11434
lagrant models remove <name>                   # Remove a runtime-added tier
lagrant models enable|disable <name>
lagrant models test <name>                     # Probe a tier with a short test request
```

## Backups (`lagrant backup`)

```bash
lagrant backup create [--mirror path|user@host:/dir] [--keep 14]
lagrant backup list
lagrant backup verify [file]
lagrant backup restore <file> --yes
lagrant backup schedule --on-calendar daily --keep 14
```

### `lagrant ui-domain`

Configure an `nginx` reverse proxy for `lagrantic-ui` on a domain or subdomain:

```bash
sudo lagrant ui-domain lagrantic.example.com --tailscale-ip <TAILSCALE_IP>
```

See [Web & Desktop UI](/commands/ui) for all flags (`--public`, `--https`, `--port`).
