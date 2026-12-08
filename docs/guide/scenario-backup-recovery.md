# Scenario 4: Automated Backups & Redundant Mirrors

Take consistent online snapshots of `agent_memory.db` while the gateway is running, verify integrity, and replicate to redundant targets.

## 1. Create & Verify a Snapshot

```bash
lagrant backup create
lagrant backup verify
lagrant backup list
```

## 2. Replicate to Redundant Mirrors

```bash
lagrant backup create --mirror /mnt/nas/lagrantic-backups --mirror user@backup-host:/backups/lagrantic --keep 14
```

## 3. Schedule Daily Backups (`systemd --user`)

```bash
lagrant backup schedule --on-calendar daily --keep 14 --mirror user@backup-host:/backups/lagrantic
systemctl --user list-timers magent-backup.timer
```

## 4. Restore

```bash
lagrant backup restore ~/.config/middle-agentic/backups/<file>.db.gz --yes
```
