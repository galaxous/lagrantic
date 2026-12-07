# 2026-12-07 · Çevrimiçi SQLite yedekleme (`magent backup`) ve OTel sabitlemesi · main'de, v0.9.0

## Durum

`main'de`, `v0.9.0` olarak yayınlandı.

## Değişenler

- **Çevrimiçi ve yedekli veritabanı yedekleme (`middle_agentic/backup.py`, `cli.py`):**
  - `magent backup create`: Gateway çalışırken `sqlite3.Connection.backup()` ile WAL uyumlu, tutarlı snapshot alır, `PRAGMA integrity_check` ile doğrular, gzip sıkıştırır, `.sha256` üretir, `--keep N` ile rotasyon yapar ve `--mirror <yol | user@host:/dizin>` ile çoklu hedefe (redundant) kopyalar.
  - `magent backup list`, `magent backup verify [dosya]`, `magent backup restore <dosya> --yes` (mevcut DB'nin geri yükleme öncesi güvenlik kopyasını saklar).
  - `magent backup schedule` / `unschedule`: Linux (`systemd --user`) üzerinde `magent-backup.timer` (`Persistent=true`) ile otomatik zamanlanmış yedekleme.
- **Bağımlılık düzeltmesi (`pyproject.toml`):** `opentelemetry-api>=1.20.0,<1.46.0` sabitlenerek `fastapi 0.165.1` + `opentelemetry-api 1.46.0` arasındaki `get_logger()` imza uyumsuzluğu giderildi.

## Doğrulama

- `./venv/bin/python -m pytest -q tests/test_backup.py`: 4 geçti.
- Canlı RackNerd gateway (`v0.9.0`) üzerinde `magent backup create`, `magent backup verify` ve `magent backup schedule` doğrulandı.

## Açık kalanlar

- İkinci bir uzak yedek hedefi (ör. Tailscale üzerinden MacBook veya S3/R2) seçildiğinde `--mirror` ile zamanlayıcıya eklenebilir.
