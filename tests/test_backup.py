"""Online SQLite backup, integrity verification, retention, redundant mirrors and restore."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from middle_agentic.backup import (
    BackupError,
    create_backup,
    list_backups,
    restore_backup,
    verify_backup,
)


def _seed_db(path: Path, count: int = 3) -> None:
    with sqlite3.connect(path) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("CREATE TABLE nodes (id TEXT PRIMARY KEY, session_id TEXT, role TEXT, content TEXT)")
        for idx in range(count):
            conn.execute(
                "INSERT INTO nodes (id, session_id, role, content) VALUES (?, ?, ?, ?)",
                (f"n{idx}", "demo", "fact", f"fact number {idx}"),
            )


def test_create_verify_and_list_compressed_backup(tmp_path: Path) -> None:
    db = tmp_path / "agent_memory.db"
    backups = tmp_path / "backups"
    _seed_db(db, count=4)

    result = create_backup(db, backups, compress=True, keep=5)
    assert result.integrity == "ok"
    assert result.compressed is True
    assert Path(result.path).is_file()
    assert Path(f"{result.path}.sha256").is_file()

    verified = verify_backup(Path(result.path))
    assert verified["ok"] is True
    assert verified["counts"]["nodes"] == 4

    listed = list_backups(backups)
    assert len(listed) == 1
    assert listed[0]["path"] == result.path


def test_backup_prunes_old_snapshots_and_mirrors_locally(tmp_path: Path) -> None:
    db = tmp_path / "agent_memory.db"
    primary = tmp_path / "backups"
    mirror = tmp_path / "mirror"
    _seed_db(db, count=2)

    r1 = create_backup(db, primary, keep=2, mirrors=[str(mirror)])
    r2 = create_backup(db, primary, keep=2, mirrors=[str(mirror)])
    r3 = create_backup(db, primary, keep=2, mirrors=[str(mirror)])

    assert r3.mirrors[0].ok is True
    assert len(list_backups(primary)) == 2
    assert len(list_backups(mirror)) == 2
    assert not Path(r1.path).exists()
    assert Path(r2.path).exists() and Path(r3.path).exists()


def test_restore_verifies_and_keeps_safety_copy(tmp_path: Path) -> None:
    db = tmp_path / "agent_memory.db"
    backups = tmp_path / "backups"
    _seed_db(db, count=3)
    snap = create_backup(db, backups)

    # Mutate live DB to simulate accidental data loss
    with sqlite3.connect(db) as conn:
        conn.execute("DELETE FROM nodes")
    assert verify_backup(db)["counts"]["nodes"] == 0

    restored = restore_backup(Path(snap.path), db)
    assert restored["counts"]["nodes"] == 3
    assert restored["safety_copy"] and Path(restored["safety_copy"]).is_file()
    assert verify_backup(db)["counts"]["nodes"] == 3


def test_corrupt_backup_is_rejected(tmp_path: Path) -> None:
    bad = tmp_path / "bad.db.gz"
    bad.write_bytes(b"not a gzip file")
    with pytest.raises(BackupError):
        verify_backup(bad)


def test_admin_backups_create_and_list(settings, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    from middle_agentic.server.api_keys import ApiKeyStore
    from middle_agentic.server.app import create_app

    monkeypatch.setenv("MAGENT_HOME", str(tmp_path))
    admin_key = "mag_admin_backup_test_0123456789"
    ApiKeyStore(settings.memory.resolved_db_path()).create("admin-backup", scopes="admin", value=admin_key)
    headers = {"Authorization": f"Bearer {admin_key}"}

    with TestClient(create_app(settings)) as client:
        created = client.post("/admin/backups", headers=headers)
        assert created.status_code == 201
        body = created.json()
        assert body["integrity"] == "ok"
        assert Path(body["path"]).is_file()

        listed = client.get("/admin/backups", headers=headers)
        assert listed.status_code == 200
        paths = [row["path"] for row in listed.json()["data"]]
        assert body["path"] in paths
