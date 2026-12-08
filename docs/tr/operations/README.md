# Operasyon: Gateway, Yedekleme ve Güvenlik

## Merkezi Gateway (RackNerd VPS)
- `roles: [gateway]`, `gateway.host: 0.0.0.0`, `port: 8000`
- `systemd --user` servisi (`magent-gateway.service`) + `loginctl enable-linger`
- UFW ile `:8000` yalnızca `tailscale0` arayüzüne açık.

## Anahtarlar ve Kapsamlar (`lagrant key`)
```bash
lagrant key create macbook-m4 --scopes memory:read,memory:write,models,admin
lagrant key list
lagrant key revoke <ad>
```

## Redundant Yedekleme
`lagrant backup create` çalışan gateway üzerinde `sqlite3.Connection.backup()` ile WAL uyumlu snapshot alır, `PRAGMA integrity_check` ile doğrular, gzip sıkıştırır ve `.sha256` üretir. `--mirror` ile yerel veya SSH/scp hedeflerine kopyalanabilir.
