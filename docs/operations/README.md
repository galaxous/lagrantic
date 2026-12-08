# Operations: Gateway, Backups & Security

## Central Gateway (Cloud VPS)
- `roles: [gateway]`, `gateway.host: 0.0.0.0`, `port: 8000`
- `systemd --user` service (`magent-gateway.service`) + `loginctl enable-linger`
- UFW firewall allowing port `8000` only on `tailscale0`.

## Scoped API Keys (`lagrant key`)
```bash
lagrant key create workstation-1 --scopes memory:read,memory:write,models,admin
lagrant key list
lagrant key revoke <name>
```

## Redundant Backups
`lagrant backup create` uses `sqlite3.Connection.backup()` for WAL-safe online snapshots, verifies with `PRAGMA integrity_check`, compresses with gzip, writes `.sha256`, and replicates to `--mirror` targets (local paths or SSH/scp hosts).
