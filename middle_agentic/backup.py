"""Online SQLite backups, integrity verification, restore, and redundant mirroring for middle-agentic.

Uses sqlite3.Connection.backup() so backups are WAL-safe and consistent while the gateway is running.
Each snapshot is verified with `PRAGMA integrity_check`, optionally gzipped, rotated locally, and
optionally mirrored to one or more redundant targets (another local/mounted path or an SSH/scp host).
"""
from __future__ import annotations

import gzip
import hashlib
import platform
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from contextlib import closing
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from middle_agentic.config import magent_home

DEFAULT_KEEP = 14
BACKUP_PREFIX = "agent_memory-"
TIMER_NAME = "magent-backup"


class BackupError(RuntimeError):
    pass


@dataclass
class MirrorResult:
    target: str
    ok: bool
    detail: str = ""


@dataclass
class BackupResult:
    path: str
    size_bytes: int
    sha256: str
    compressed: bool
    integrity: str
    pruned: int = 0
    mirrors: list[MirrorResult] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def default_backup_dir() -> Path:
    return magent_home() / "backups"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_remote_target(target: str) -> bool:
    """True for scp-style targets like user@host:/dir or host:/dir (not Windows drive letters)."""
    if "://" in target:
        return False
    host, sep, rest = target.partition(":")
    return bool(sep and rest and len(host) > 1 and "/" not in host and "\\" not in host)


def _check_sqlite_file(path: Path) -> dict[str, Any]:
    with closing(sqlite3.connect(f"file:{path}?mode=ro", uri=True)) as conn:
        row = conn.execute("PRAGMA integrity_check").fetchone()
        integrity = str(row[0]) if row else "unknown"
        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        counts: dict[str, int] = {}
        for table in ("nodes", "edges", "api_keys", "usage"):
            if table in tables:
                counts[table] = int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
    return {"integrity": integrity, "counts": counts}


def verify_backup(backup_path: Path) -> dict[str, Any]:
    """Verify a .db or .db.gz backup with SQLite PRAGMA integrity_check."""
    path = Path(backup_path).expanduser()
    if not path.is_file():
        raise BackupError(f"backup file not found: {path}")
    if path.suffix == ".gz":
        with tempfile.TemporaryDirectory() as tmp:
            extracted = Path(tmp) / "verify.db"
            try:
                with gzip.open(path, "rb") as src, extracted.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
            except OSError as exc:
                raise BackupError(f"failed to decompress {path}: {exc}") from exc
            info = _check_sqlite_file(extracted)
    else:
        info = _check_sqlite_file(path)
    return {
        "path": str(path),
        "size_bytes": path.stat().st_size,
        "sha256": _sha256(path),
        "ok": info["integrity"] == "ok",
        **info,
    }


def list_backups(dest_dir: Path | None = None) -> list[dict[str, Any]]:
    directory = Path(dest_dir or default_backup_dir()).expanduser()
    if not directory.is_dir():
        return []
    files = sorted(
        (
            p
            for p in directory.iterdir()
            if p.is_file() and p.name.startswith(BACKUP_PREFIX) and (p.name.endswith(".db") or p.name.endswith(".db.gz"))
        ),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return [
        {
            "name": p.name,
            "path": str(p),
            "size_bytes": p.stat().st_size,
            "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p.stat().st_mtime)),
        }
        for p in files
    ]


def _prune_dir(directory: Path, keep: int) -> int:
    if keep <= 0 or not directory.is_dir():
        return 0
    files = sorted(
        (
            p
            for p in directory.iterdir()
            if p.is_file() and p.name.startswith(BACKUP_PREFIX) and (p.name.endswith(".db") or p.name.endswith(".db.gz"))
        ),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    removed = 0
    for stale in files[keep:]:
        stale.unlink(missing_ok=True)
        Path(f"{stale}.sha256").unlink(missing_ok=True)
        removed += 1
    return removed


def _mirror_one(backup_file: Path, target: str, keep: int) -> MirrorResult:
    if _is_remote_target(target):
        cmd = ["scp", "-q", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", str(backup_file), target]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode == 0:
            return MirrorResult(target=target, ok=True, detail="copied via scp")
        return MirrorResult(target=target, ok=False, detail=(proc.stderr or proc.stdout).strip()[:200] or f"scp exited {proc.returncode}")
    dest = Path(target).expanduser()
    try:
        dest.mkdir(parents=True, exist_ok=True)
        copied = dest / backup_file.name
        shutil.copy2(backup_file, copied)
        _prune_dir(dest, keep)
        return MirrorResult(target=str(dest), ok=True, detail=f"copied to {copied}")
    except OSError as exc:
        return MirrorResult(target=target, ok=False, detail=str(exc))


def create_backup(
    db_path: Path,
    dest_dir: Path | None = None,
    *,
    compress: bool = True,
    keep: int = DEFAULT_KEEP,
    mirrors: list[str] | tuple[str, ...] = (),
) -> BackupResult:
    """Take a consistent online SQLite snapshot, verify it, rotate old backups, and copy to mirrors."""
    source_path = Path(db_path).expanduser()
    if not source_path.is_file():
        raise BackupError(f"database not found: {source_path}")
    target_dir = Path(dest_dir or default_backup_dir()).expanduser()
    target_dir.mkdir(parents=True, exist_ok=True)

    stamp = time.strftime("%Y%m%d-%H%M%SZ", time.gmtime())
    raw_name = f"{BACKUP_PREFIX}{stamp}.db"
    final_path = target_dir / (f"{raw_name}.gz" if compress else raw_name)
    # Avoid collisions if two backups run within the same second.
    suffix_idx = 1
    while final_path.exists():
        alt = f"{BACKUP_PREFIX}{stamp}-{suffix_idx}.db"
        final_path = target_dir / (f"{alt}.gz" if compress else alt)
        suffix_idx += 1

    with tempfile.TemporaryDirectory(dir=target_dir) as tmp:
        snap = Path(tmp) / "snapshot.db"
        with closing(sqlite3.connect(source_path, timeout=30)) as src, closing(sqlite3.connect(snap)) as dst:
            src.backup(dst)
        check = _check_sqlite_file(snap)
        if check["integrity"] != "ok":
            raise BackupError(f"snapshot failed integrity_check: {check['integrity']}")
        if compress:
            staged = Path(tmp) / final_path.name
            with snap.open("rb") as src_f, gzip.open(staged, "wb", compresslevel=6) as dst_f:
                shutil.copyfileobj(src_f, dst_f)
            staged.replace(final_path)
        else:
            snap.replace(final_path)

    final_path.chmod(0o600)
    digest = _sha256(final_path)
    Path(f"{final_path}.sha256").write_text(f"{digest}  {final_path.name}\n", encoding="utf-8")
    pruned = _prune_dir(target_dir, keep)
    mirror_results = [_mirror_one(final_path, target, keep) for target in mirrors if target.strip()]
    return BackupResult(
        path=str(final_path),
        size_bytes=final_path.stat().st_size,
        sha256=digest,
        compressed=compress,
        integrity=check["integrity"],
        pruned=pruned,
        mirrors=mirror_results,
    )


def restore_backup(backup_path: Path, db_path: Path) -> dict[str, Any]:
    """Verify backup_path, save a pre-restore copy of db_path if it exists, and atomically restore."""
    info = verify_backup(backup_path)
    if not info["ok"]:
        raise BackupError(f"refusing to restore corrupt backup: {info['integrity']}")
    src = Path(backup_path).expanduser()
    dst = Path(db_path).expanduser()
    dst.parent.mkdir(parents=True, exist_ok=True)

    safety_copy: str | None = None
    if dst.is_file():
        stamp = time.strftime("%Y%m%d-%H%M%SZ", time.gmtime())
        safety = dst.with_name(f"{dst.name}.before-restore-{stamp}")
        shutil.copy2(dst, safety)
        safety_copy = str(safety)

    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        staged = Path(tmp) / "restored.db"
        if src.suffix == ".gz":
            with gzip.open(src, "rb") as f_in, staged.open("wb") as f_out:
                shutil.copyfileobj(f_in, f_out)
        else:
            shutil.copy2(src, staged)
        staged.replace(dst)
    for ext in ("-wal", "-shm"):
        Path(f"{dst}{ext}").unlink(missing_ok=True)
    return {"restored_to": str(dst), "from": str(src), "safety_copy": safety_copy, "counts": info["counts"]}


def install_backup_schedule(
    dest_dir: Path | None = None,
    *,
    on_calendar: str = "daily",
    keep: int = DEFAULT_KEEP,
    mirrors: list[str] | tuple[str, ...] = (),
) -> str:
    """Install a systemd user timer on Linux to run `magent backup create` automatically."""
    if platform.system() != "Linux":
        raise BackupError("automated backup timer install is currently supported on Linux (systemd --user)")
    unit_dir = Path.home() / ".config" / "systemd" / "user"
    unit_dir.mkdir(parents=True, exist_ok=True)
    args = [sys.executable, "-m", "middle_agentic", "backup", "create", "--keep", str(keep)]
    if dest_dir is not None:
        args.extend(["--dir", str(Path(dest_dir).expanduser())])
    for target in mirrors:
        if target.strip():
            args.extend(["--mirror", target.strip()])
    exec_start = " ".join(f'"{item}"' if " " in item else item for item in args)
    service = (
        "[Unit]\n"
        "Description=middle-agentic SQLite backup\n\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"ExecStart={exec_start}\n"
    )
    timer = (
        "[Unit]\n"
        "Description=middle-agentic scheduled SQLite backup\n\n"
        "[Timer]\n"
        f"OnCalendar={on_calendar}\n"
        "Persistent=true\n\n"
        "[Install]\n"
        "WantedBy=timers.target\n"
    )
    service_path = unit_dir / f"{TIMER_NAME}.service"
    timer_path = unit_dir / f"{TIMER_NAME}.timer"
    service_path.write_text(service, encoding="utf-8")
    timer_path.write_text(timer, encoding="utf-8")
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
    subprocess.run(["systemctl", "--user", "enable", "--now", f"{TIMER_NAME}.timer"], check=True)
    return f"systemd timer enabled: {timer_path} (OnCalendar={on_calendar})"


def uninstall_backup_schedule() -> str:
    if platform.system() != "Linux":
        raise BackupError("automated backup timer uninstall is currently supported on Linux (systemd --user)")
    unit_dir = Path.home() / ".config" / "systemd" / "user"
    subprocess.run(["systemctl", "--user", "disable", "--now", f"{TIMER_NAME}.timer"], check=False)
    for ext in (".service", ".timer"):
        (unit_dir / f"{TIMER_NAME}{ext}").unlink(missing_ok=True)
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=False)
    return f"systemd timer removed ({TIMER_NAME}.timer)"


def schedule_status(dest_dir: Path | None = None) -> dict[str, Any]:
    """Return backup timer state (Linux systemd --user) and latest snapshot summary."""
    backups = list_backups(dest_dir)
    info: dict[str, Any] = {
        "platform": platform.system(),
        "timer_supported": platform.system() == "Linux",
        "enabled": None,
        "active": None,
        "next_trigger": None,
        "last_trigger": None,
        "backup_count": len(backups),
        "latest_backup": backups[0] if backups else None,
    }
    if platform.system() != "Linux":
        return info

    enabled = subprocess.run(
        ["systemctl", "--user", "is-enabled", f"{TIMER_NAME}.timer"],
        capture_output=True, text=True,
    )
    active = subprocess.run(
        ["systemctl", "--user", "is-active", f"{TIMER_NAME}.timer"],
        capture_output=True, text=True,
    )
    show = subprocess.run(
        ["systemctl", "--user", "show", f"{TIMER_NAME}.timer",
         "--property=NextElapseUSecRealtime,LastTriggerUSec"],
        capture_output=True, text=True,
    )
    props: dict[str, str] = {}
    for line in show.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            props[k.strip()] = v.strip()
    info["enabled"] = enabled.stdout.strip() or "unknown"
    info["active"] = active.stdout.strip() or "unknown"
    info["next_trigger"] = props.get("NextElapseUSecRealtime") or None
    info["last_trigger"] = props.get("LastTriggerUSec") or None
    return info
