# Senaryo 4: Otomatik Yedekleme ve Redundant Mirror

Çalışan gateway üzerinde `agent_memory.db` veritabanını kesintisiz yedekleme, doğrulama ve ikinci bir hedefe kopyalama adımları.

## 1. Anlık Yedek Alma ve Doğrulama

```bash
lagrant backup create
lagrant backup verify
lagrant backup list
```

## 2. Redundant Mirror ile Uzak/Yerel Kopya

```bash
lagrant backup create --mirror /mnt/nas/lagrantic-backups --mirror user@backup-host:/backups/lagrantic --keep 14
```

## 3. Günlük Otomatik Zamanlayıcı (`systemd --user`)

```bash
lagrant backup schedule --on-calendar daily --keep 14 --mirror user@backup-host:/backups/lagrantic
systemctl --user list-timers magent-backup.timer
```

## 4. Geri Yükleme

```bash
lagrant backup restore ~/.config/middle-agentic/backups/<dosya>.db.gz --yes
```
