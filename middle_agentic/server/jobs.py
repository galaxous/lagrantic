"""Lightweight SQLite-backed recurring jobs and linear multi-step runner for Lagrantic / Hermes.

Supports:
- Schedules: manual, interval (seconds), or standard 5-field cron (minute hour dom month dow)
- Linear step chains (1..5 steps) with `{{prev}}` output forwarding:
    * `llm`: runs through the gateway ModelRouter (respecting budget & fallback chain)
    * `http_get`: read-only HTTP GET with timeout and body cap
    * `health`: gateway health, ready models, memory stats, and budget snapshot
    * `gh_safe`: read-only `gh-safe` CLI invocation (no shell, strict subcommand allowlist)
- Guardrails: skip-overlap for scheduled ticks, per-step timeout (default 120s),
  automatic retry (default 1), and optional Telegram notifications.
"""
from __future__ import annotations

import asyncio
import datetime as _dt
import json
import logging
import shutil
import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path
from typing import TYPE_CHECKING, Any

import httpx

from middle_agentic.memory.graph import format_context, normalise_session_id
from middle_agentic.providers.chain import AllTiersFailedError, UnknownModelError
from middle_agentic.server.budget import decide, effective_budget
from middle_agentic.server.usage import UsageLedger

if TYPE_CHECKING:
    from middle_agentic.server.state import GatewayState

logger = logging.getLogger("middle_agentic.jobs")

MAX_STEPS = 5
MAX_HTTP_BYTES = 32_768
MAX_OUTPUT_CHARS = 16_000
WAIT_INPUT_TTL_SECONDS = 86_400.0
VALID_STEP_TYPES = frozenset({"llm", "http_get", "health", "gh_safe", "wait_input"})
VALID_SCHEDULE_KINDS = frozenset({"manual", "interval", "cron"})
GH_SAFE_RO_SUBCOMMANDS = frozenset({"status", "list", "view", "diff", "checks", "search"})

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL UNIQUE,
    description     TEXT NOT NULL DEFAULT '',
    schedule_kind   TEXT NOT NULL DEFAULT 'manual',
    schedule_value  TEXT NOT NULL DEFAULT '',
    steps_json      TEXT NOT NULL,
    session_id      TEXT NOT NULL,
    model           TEXT,
    timeout_seconds REAL NOT NULL DEFAULT 120.0,
    max_retries     INTEGER NOT NULL DEFAULT 1,
    notify_telegram INTEGER NOT NULL DEFAULT 0,
    enabled         INTEGER NOT NULL DEFAULT 1,
    next_run_at     REAL,
    last_run_at     REAL,
    created_at      REAL NOT NULL,
    updated_at      REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS job_runs (
    id              TEXT PRIMARY KEY,
    job_id          TEXT NOT NULL,
    job_name        TEXT NOT NULL,
    trigger         TEXT NOT NULL,
    status          TEXT NOT NULL,
    started_at      REAL NOT NULL,
    finished_at     REAL,
    duration_ms     INTEGER,
    model           TEXT,
    output          TEXT NOT NULL DEFAULT '',
    error           TEXT,
    steps_log_json  TEXT NOT NULL DEFAULT '[]',
    current_step    INTEGER NOT NULL DEFAULT 0,
    wait_prompt     TEXT,
    expires_at      REAL,
    FOREIGN KEY(job_id) REFERENCES jobs(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_job_runs_job_started ON job_runs(job_id, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_job_runs_started ON job_runs(started_at DESC);
"""


class JobError(ValueError):
    """Invalid job definition or operation."""


class JobConflictError(JobError):
    """Run is not in a resumable waiting_input state."""


# -- 5-field cron evaluator (zero external dependencies) ---------------------------------
def _parse_cron_field(expr: str, lo: int, hi: int) -> set[int]:
    out: set[int] = set()
    for part in expr.split(","):
        part = part.strip()
        if not part:
            raise JobError(f"empty cron field segment in '{expr}'")
        step = 1
        if "/" in part:
            base, step_str = part.split("/", 1)
            try:
                step = int(step_str)
            except ValueError as exc:
                raise JobError(f"invalid cron step '{step_str}'") from exc
            if step <= 0:
                raise JobError(f"cron step must be > 0, got {step}")
        else:
            base = part
        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            a, b = base.split("-", 1)
            try:
                start, end = int(a), int(b)
            except ValueError as exc:
                raise JobError(f"invalid cron range '{base}'") from exc
        else:
            try:
                val = int(base)
            except ValueError as exc:
                raise JobError(f"invalid cron value '{base}'") from exc
            if "/" in part:
                start, end = val, hi
            else:
                start, end = val, val
        if start < lo or end > hi or start > end:
            raise JobError(f"cron value out of range [{lo}..{hi}]: '{part}'")
        out.update(range(start, end + 1, step))
    if not out:
        raise JobError(f"cron field '{expr}' matched nothing")
    return out


def parse_cron(expr: str) -> tuple[set[int], set[int], set[int], set[int], set[int]]:
    parts = expr.strip().split()
    if len(parts) != 5:
        raise JobError("cron must have 5 fields: 'minute hour day-of-month month day-of-week'")
    minutes = _parse_cron_field(parts[0], 0, 59)
    hours = _parse_cron_field(parts[1], 0, 23)
    doms = _parse_cron_field(parts[2], 1, 31)
    months = _parse_cron_field(parts[3], 1, 12)
    raw_dows = _parse_cron_field(parts[4], 0, 7)
    # Normalise Sunday (7 -> 0), then convert to Python weekday (Mon=0..Sun=6)
    dows = {6 if (d % 7) == 0 else (d - 1) for d in raw_dows}
    return minutes, hours, doms, months, dows


def next_cron_time(expr: str, after: float | None = None) -> float:
    minutes, hours, doms, months, dows = parse_cron(expr)
    base_ts = after if after is not None else time.time()
    dt = _dt.datetime.fromtimestamp(base_ts).replace(second=0, microsecond=0) + _dt.timedelta(minutes=1)
    # Search up to 366 days ahead (527_040 minutes max, with fast-skipping by month/day/hour)
    limit = dt + _dt.timedelta(days=366)
    while dt <= limit:
        if dt.month not in months:
            if dt.month == 12:
                dt = dt.replace(year=dt.year + 1, month=1, day=1, hour=0, minute=0)
            else:
                dt = dt.replace(month=dt.month + 1, day=1, hour=0, minute=0)
            continue
        if dt.day not in doms or dt.weekday() not in dows:
            dt = (dt + _dt.timedelta(days=1)).replace(hour=0, minute=0)
            continue
        if dt.hour not in hours:
            dt = (dt + _dt.timedelta(hours=1)).replace(minute=0)
            continue
        if dt.minute not in minutes:
            dt = dt + _dt.timedelta(minutes=1)
            continue
        return dt.timestamp()
    raise JobError(f"cron expression '{expr}' has no trigger within 366 days")


def compute_next_run(schedule_kind: str, schedule_value: str, enabled: bool, after: float | None = None) -> float | None:
    if not enabled or schedule_kind == "manual":
        return None
    now = after if after is not None else time.time()
    if schedule_kind == "interval":
        try:
            sec = float(schedule_value)
        except ValueError as exc:
            raise JobError(f"interval schedule_value must be seconds, got '{schedule_value}'") from exc
        if sec < 30:
            raise JobError("interval must be at least 30 seconds")
        return now + sec
    if schedule_kind == "cron":
        return next_cron_time(schedule_value, after=now)
    raise JobError(f"unknown schedule_kind '{schedule_kind}'")


def validate_steps(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not steps:
        raise JobError("at least one step is required")
    if len(steps) > MAX_STEPS:
        raise JobError(f"at most {MAX_STEPS} steps are allowed")
    cleaned: list[dict[str, Any]] = []
    for idx, raw in enumerate(steps, start=1):
        if not isinstance(raw, dict):
            raise JobError(f"step {idx} must be an object")
        stype = str(raw.get("type", "")).strip()
        if stype not in VALID_STEP_TYPES:
            raise JobError(f"step {idx}: unsupported type '{stype}' (allowed: {sorted(VALID_STEP_TYPES)})")
        step: dict[str, Any] = {"type": stype}
        if stype == "llm":
            prompt = str(raw.get("prompt", "")).strip()
            if not prompt:
                raise JobError(f"step {idx} (llm): 'prompt' is required")
            step["prompt"] = prompt
            if raw.get("model"):
                step["model"] = str(raw["model"]).strip()
            if raw.get("system"):
                step["system"] = str(raw["system"]).strip()
        elif stype == "http_get":
            url = str(raw.get("url", "")).strip()
            if not (url.startswith("http://") or url.startswith("https://")):
                raise JobError(f"step {idx} (http_get): 'url' must start with http:// or https://")
            step["url"] = url
            if raw.get("timeout") is not None:
                step["timeout"] = max(1.0, min(float(raw["timeout"]), 60.0))
        elif stype == "gh_safe":
            args = raw.get("args")
            if not isinstance(args, list) or not args or not all(isinstance(a, str) and a.strip() for a in args):
                raise JobError(f"step {idx} (gh_safe): 'args' must be a non-empty list of strings")
            if not any(a in GH_SAFE_RO_SUBCOMMANDS for a in args[:3]):
                raise JobError(f"step {idx} (gh_safe): only read-only subcommands {sorted(GH_SAFE_RO_SUBCOMMANDS)} are allowed")
            step["args"] = [a.strip() for a in args]
        elif stype == "wait_input":
            step["prompt"] = str(raw.get("prompt") or "Awaiting approval or input to continue.").strip()
        cleaned.append(step)
    return cleaned


# -- SQLite store ------------------------------------------------------------------------
class JobStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)
            existing = {r[1] for r in conn.execute("PRAGMA table_info(job_runs)").fetchall()}
            for col, ddl in (
                ("current_step", "INTEGER NOT NULL DEFAULT 0"),
                ("wait_prompt", "TEXT"),
                ("expires_at", "REAL"),
            ):
                if col not in existing:
                    conn.execute(f"ALTER TABLE job_runs ADD COLUMN {col} {ddl}")
            conn.commit()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @staticmethod
    def _row_to_job(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "name": row["name"],
            "description": row["description"],
            "schedule_kind": row["schedule_kind"],
            "schedule_value": row["schedule_value"],
            "steps": json.loads(row["steps_json"]),
            "session_id": row["session_id"],
            "model": row["model"],
            "timeout_seconds": row["timeout_seconds"],
            "max_retries": row["max_retries"],
            "notify_telegram": row["notify_telegram"],
            "enabled": bool(row["enabled"]),
            "next_run_at": row["next_run_at"],
            "last_run_at": row["last_run_at"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    @staticmethod
    def _row_to_run(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "job_id": row["job_id"],
            "job_name": row["job_name"],
            "trigger": row["trigger"],
            "status": row["status"],
            "started_at": row["started_at"],
            "finished_at": row["finished_at"],
            "duration_ms": row["duration_ms"],
            "model": row["model"],
            "output": row["output"],
            "error": row["error"],
            "steps_log": json.loads(row["steps_log_json"] or "[]"),
            "current_step": row["current_step"],
            "wait_prompt": row["wait_prompt"],
            "expires_at": row["expires_at"],
        }

    def list_jobs(self) -> list[dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall()
            jobs = [self._row_to_job(r) for r in rows]
            for job in jobs:
                last = conn.execute(
                    "SELECT status, finished_at, duration_ms, error FROM job_runs WHERE job_id = ? ORDER BY started_at DESC LIMIT 1",
                    (job["id"],),
                ).fetchone()
                job["last_status"] = last["status"] if last else None
                job["last_duration_ms"] = last["duration_ms"] if last else None
                job["last_error"] = last["error"] if last else None
        return jobs

    def get_job(self, job_id_or_name: str) -> dict[str, Any] | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM jobs WHERE id = ? OR name = ?",
                (job_id_or_name, job_id_or_name),
            ).fetchone()
        return self._row_to_job(row) if row else None

    def create_job(
        self,
        *,
        name: str,
        steps: list[dict[str, Any]],
        description: str = "",
        schedule_kind: str = "manual",
        schedule_value: str = "",
        session_id: str | None = None,
        model: str | None = None,
        timeout_seconds: float = 120.0,
        max_retries: int = 1,
        notify_telegram: int = 0,
        enabled: bool = True,
    ) -> dict[str, Any]:
        clean_name = name.strip()
        if not clean_name:
            raise JobError("job name is required")
        if schedule_kind not in VALID_SCHEDULE_KINDS:
            raise JobError(f"invalid schedule_kind '{schedule_kind}'")
        clean_steps = validate_steps(steps)
        now = time.time()
        next_run = compute_next_run(schedule_kind, schedule_value, enabled, after=now)
        sid = normalise_session_id(session_id.strip() if session_id and session_id.strip() else f"job:{clean_name}")
        job_id = uuid.uuid4().hex[:12]
        try:
            with closing(self._connect()) as conn:
                conn.execute(
                    """
                    INSERT INTO jobs (
                        id, name, description, schedule_kind, schedule_value, steps_json,
                        session_id, model, timeout_seconds, max_retries, notify_telegram,
                        enabled, next_run_at, last_run_at, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
                    """,
                    (
                        job_id, clean_name, description.strip(), schedule_kind, schedule_value.strip(),
                        json.dumps(clean_steps), sid, model.strip() if model else None,
                        float(timeout_seconds), int(max_retries), int(notify_telegram),
                        1 if enabled else 0, next_run, now, now,
                    ),
                )
                conn.commit()
        except sqlite3.IntegrityError as exc:
            raise JobError(f"a job named '{clean_name}' already exists") from exc
        return self.get_job(job_id)  # type: ignore[return-value]

    def update_job(self, job_id: str, patch: dict[str, Any]) -> dict[str, Any]:
        current = self.get_job(job_id)
        if not current:
            raise JobError(f"no job '{job_id}'")
        name = str(patch.get("name", current["name"])).strip()
        if not name:
            raise JobError("job name cannot be empty")
        description = str(patch.get("description", current["description"])).strip()
        schedule_kind = str(patch.get("schedule_kind", current["schedule_kind"]))
        if schedule_kind not in VALID_SCHEDULE_KINDS:
            raise JobError(f"invalid schedule_kind '{schedule_kind}'")
        schedule_value = str(patch.get("schedule_value", current["schedule_value"])).strip()
        steps = validate_steps(patch["steps"]) if "steps" in patch and patch["steps"] is not None else current["steps"]
        session_id = normalise_session_id(str(patch.get("session_id") or current["session_id"]))
        model = patch["model"] if "model" in patch else current["model"]
        model = model.strip() if isinstance(model, str) and model.strip() else None
        timeout_seconds = float(patch.get("timeout_seconds", current["timeout_seconds"]))
        max_retries = int(patch.get("max_retries", current["max_retries"]))
        notify_telegram = int(patch.get("notify_telegram", current["notify_telegram"]))
        enabled = bool(patch.get("enabled", current["enabled"]))
        now = time.time()
        next_run = compute_next_run(schedule_kind, schedule_value, enabled, after=now)
        try:
            with closing(self._connect()) as conn:
                conn.execute(
                    """
                    UPDATE jobs SET
                        name = ?, description = ?, schedule_kind = ?, schedule_value = ?,
                        steps_json = ?, session_id = ?, model = ?, timeout_seconds = ?,
                        max_retries = ?, notify_telegram = ?, enabled = ?, next_run_at = ?,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        name, description, schedule_kind, schedule_value, json.dumps(steps),
                        session_id, model, timeout_seconds, max_retries, notify_telegram,
                        1 if enabled else 0, next_run, now, current["id"],
                    ),
                )
                conn.commit()
        except sqlite3.IntegrityError as exc:
            raise JobError(f"a job named '{name}' already exists") from exc
        return self.get_job(current["id"])  # type: ignore[return-value]

    def delete_job(self, job_id: str) -> bool:
        current = self.get_job(job_id)
        if not current:
            return False
        with closing(self._connect()) as conn:
            conn.execute("DELETE FROM jobs WHERE id = ?", (current["id"],))
            conn.commit()
        return True

    def due_jobs(self, now: float | None = None) -> list[dict[str, Any]]:
        ts = now if now is not None else time.time()
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM jobs WHERE enabled = 1 AND next_run_at IS NOT NULL AND next_run_at <= ? ORDER BY next_run_at ASC",
                (ts,),
            ).fetchall()
        return [self._row_to_job(r) for r in rows]

    def has_active_run(self, job_id: str) -> bool:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT 1 FROM job_runs WHERE job_id = ? AND status IN ('running', 'waiting_input') LIMIT 1",
                (job_id,),
            ).fetchone()
        return row is not None

    def mark_scheduled_advance(self, job: dict[str, Any], now: float | None = None) -> None:
        ts = now if now is not None else time.time()
        next_run = compute_next_run(job["schedule_kind"], job["schedule_value"], job["enabled"], after=ts)
        with closing(self._connect()) as conn:
            conn.execute("UPDATE jobs SET last_run_at = ?, next_run_at = ?, updated_at = ? WHERE id = ?", (ts, next_run, ts, job["id"]))
            conn.commit()

    def create_run(self, job: dict[str, Any], trigger: str, status: str = "running") -> dict[str, Any]:
        run_id = uuid.uuid4().hex[:12]
        now = time.time()
        finished = now if status in ("skipped", "completed", "failed") else None
        with closing(self._connect()) as conn:
            conn.execute(
                """
                INSERT INTO job_runs (id, job_id, job_name, trigger, status, started_at, finished_at, duration_ms, output, steps_log_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, '', '[]')
                """,
                (run_id, job["id"], job["name"], trigger, status, now, finished, 0 if finished else None),
            )
            conn.commit()
        return self.get_run(run_id)  # type: ignore[return-value]

    def finish_run(
        self,
        run_id: str,
        *,
        status: str,
        output: str = "",
        error: str | None = None,
        model: str | None = None,
        steps_log: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        now = time.time()
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT started_at FROM job_runs WHERE id = ?", (run_id,)).fetchone()
            started_at = float(row["started_at"]) if row else now
            duration_ms = max(0, int((now - started_at) * 1000))
            conn.execute(
                """
                UPDATE job_runs SET status = ?, finished_at = ?, duration_ms = ?, model = ?, output = ?, error = ?, steps_log_json = ?
                WHERE id = ?
                """,
                (status, now, duration_ms, model, output[:MAX_OUTPUT_CHARS], error, json.dumps(steps_log or []), run_id),
            )
            conn.commit()
        return self.get_run(run_id)  # type: ignore[return-value]

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM job_runs WHERE id = ?", (run_id,)).fetchone()
        return self._row_to_run(row) if row else None

    def pause_run(
        self,
        run_id: str,
        *,
        next_step: int,
        wait_prompt: str,
        output: str = "",
        model: str | None = None,
        steps_log: list[dict[str, Any]] | None = None,
        ttl_seconds: float = WAIT_INPUT_TTL_SECONDS,
    ) -> dict[str, Any]:
        expires_at = time.time() + ttl_seconds
        with closing(self._connect()) as conn:
            conn.execute(
                """
                UPDATE job_runs
                SET status = 'waiting_input', current_step = ?, wait_prompt = ?, expires_at = ?,
                    output = ?, model = ?, steps_log_json = ?
                WHERE id = ?
                """,
                (next_step, wait_prompt[:1000], expires_at, output[:MAX_OUTPUT_CHARS], model, json.dumps(steps_log or []), run_id),
            )
            conn.commit()
        return self.get_run(run_id)  # type: ignore[return-value]

    def claim_waiting_run(self, run_id: str) -> dict[str, Any]:
        """Atomically transition a waiting_input run to running so concurrent UI+Telegram replies cannot double-run."""
        with closing(self._connect()) as conn:
            cur = conn.execute(
                "UPDATE job_runs SET status = 'running', wait_prompt = NULL, expires_at = NULL WHERE id = ? AND status = 'waiting_input'",
                (run_id,),
            )
            conn.commit()
            if cur.rowcount != 1:
                row = conn.execute("SELECT status FROM job_runs WHERE id = ?", (run_id,)).fetchone()
                if row is None:
                    raise JobError(f"no run '{run_id}'")
                raise JobConflictError(f"run '{run_id}' is '{row['status']}', not 'waiting_input'")
        return self.get_run(run_id)  # type: ignore[return-value]

    def expire_stale_waiting_runs(self, now: float | None = None) -> int:
        ts = now if now is not None else time.time()
        with closing(self._connect()) as conn:
            cur = conn.execute(
                """
                UPDATE job_runs
                SET status = 'expired', finished_at = ?, error = 'expired after waiting for input',
                    wait_prompt = NULL, expires_at = NULL
                WHERE status = 'waiting_input' AND expires_at IS NOT NULL AND expires_at <= ?
                """,
                (ts, ts),
            )
            conn.commit()
            return cur.rowcount

    def list_runs(self, job_id: str | None = None, status: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if job_id:
            clauses.append("job_id = ?")
            params.append(job_id)
        if status:
            clauses.append("status = ?")
            params.append(status)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        with closing(self._connect()) as conn:
            rows = conn.execute(
                f"SELECT * FROM job_runs {where} ORDER BY started_at DESC LIMIT ?",
                params,
            ).fetchall()
        return [self._row_to_run(r) for r in rows]


# -- Step execution & scheduler ----------------------------------------------------------
async def _notify_telegram(text: str) -> None:
    """Best-effort Telegram push via existing telegram.env; never raises."""
    try:
        from middle_agentic.telegram_bot import _ipv4_client, load_telegram_config, send_message

        cfg = load_telegram_config()
    except Exception:  # noqa: BLE001
        return
    try:
        async with _ipv4_client(timeout=20.0) as client:
            for uid in cfg.allowed_users:
                await send_message(client, cfg.bot_token, uid, text)
    except Exception:  # noqa: BLE001
        logger.debug("telegram notification failed", exc_info=True)


async def _run_step(state: GatewayState, job: dict[str, Any], step: dict[str, Any], prev: str) -> tuple[str, str | None]:
    stype = step["type"]
    if stype == "health":
        chain = await state.router.describe()
        ready = sum(1 for c in chain if c.get("available"))
        mem = await state.memory.stats() if state.memory_enabled else {}
        daily, on_exceed = state.budget_policy()
        spent = state.usage.spent_on(UsageLedger.today())
        summary = {
            "node": state.settings.node.name,
            "models_ready": f"{ready}/{len(chain)}",
            "memory": mem,
            "budget": {"spent_usd": round(spent, 4), "daily_usd": daily, "on_exceed": on_exceed},
        }
        return json.dumps(summary, ensure_ascii=False, indent=2), None

    if stype == "http_get":
        url = step["url"].replace("{{prev}}", prev.strip())
        timeout = float(step.get("timeout", 15.0))
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            resp = await client.get(url)
            body = resp.text[:MAX_HTTP_BYTES]
            if resp.status_code >= 400:
                raise RuntimeError(f"HTTP {resp.status_code} from {url}: {body[:300]}")
            return body, None

    if stype == "gh_safe":
        binary = shutil.which("gh-safe") or "/usr/local/bin/gh-safe"
        if not Path(binary).exists():
            raise RuntimeError("gh-safe binary not found on this host")
        args = [a.replace("{{prev}}", prev.strip()) for a in step["args"]]
        proc = await asyncio.create_subprocess_exec(
            binary, *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()
        if proc.returncode != 0:
            raise RuntimeError(f"gh-safe exited {proc.returncode}: {stderr.decode(errors='replace').strip()[:400]}")
        return stdout.decode(errors="replace")[:MAX_OUTPUT_CHARS], None

    if stype == "llm":
        prompt = step["prompt"].replace("{{prev}}", prev)
        messages: list[dict[str, Any]] = []
        if step.get("system"):
            messages.append({"role": "system", "content": step["system"]})
        if state.memory_enabled:
            rows = await state.memory.fetch_context(job["session_id"], prompt)
            ctx = format_context(rows, state.settings.memory.snippet_chars)
            await state.memory.record_context_metric("job", job["session_id"], len(rows), len(ctx or ""))
            if ctx:
                messages.append({"role": "system", "content": ctx})
        messages.append({"role": "user", "content": prompt})

        requested_model = step.get("model") or job.get("model") or "auto"
        try:
            candidates = state.router.select(requested_model)
        except UnknownModelError as exc:
            raise RuntimeError(str(exc)) from exc

        daily, on_exceed = state.budget_policy()
        key_name = f"job:{job['name']}"
        budget = effective_budget(daily, None)
        spent = state.usage.spent_on(UsageLedger.today(), key_name)
        reserved = state.reservations.reserved(key_name)
        decision = decide(
            candidates,
            spent_usd=spent,
            reserved_usd=reserved,
            budget_usd=budget,
            on_exceed=on_exceed,
            messages=messages,
            params={},
        )
        if decision.status == "blocked":
            raise RuntimeError(f"daily budget exceeded (${decision.spent_usd:.4f} / ${daily:.2f})")

        reservation = state.reservations.reserve(key_name, decision.estimated_usd)
        ctx = {"key": key_name, "job": key_name, "stream": False}
        try:
            response, tier, _attempts = await state.router.complete(messages, {}, tiers=decision.tiers, ctx=ctx)
        except AllTiersFailedError as exc:
            raise RuntimeError(f"all model tiers failed: {exc}") from exc
        finally:
            state.reservations.release(reservation)

        payload = response.model_dump() if hasattr(response, "model_dump") else dict(response)
        choices = payload.get("choices") or []
        content = ""
        if choices:
            content = str((choices[0].get("message") or {}).get("content") or "")
        return content, tier.name

    raise JobError(f"unsupported step type '{stype}'")


async def _execute_steps_from(
    state: GatewayState,
    job: dict[str, Any],
    run_id: str,
    *,
    trigger: str,
    start_index: int = 0,
    prev_output: str = "",
    serving_model: str | None = None,
    steps_log: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    store = state.jobs
    log = list(steps_log or [])
    timeout = max(5.0, float(job.get("timeout_seconds") or 120.0))
    max_retries = max(0, int(job.get("max_retries") or 0))

    try:
        for i in range(start_index, len(job["steps"])):
            idx = i + 1
            step = job["steps"][i]
            if step["type"] == "wait_input":
                prompt_text = str(step.get("prompt") or "Awaiting approval or input to continue.").replace(
                    "{{prev}}", prev_output
                )
                log.append({
                    "step": idx,
                    "type": "wait_input",
                    "status": "waiting_input",
                    "attempts": 1,
                    "duration_ms": 0,
                    "output": prompt_text[:500],
                })
                paused = store.pause_run(
                    run_id,
                    next_step=i + 1,
                    wait_prompt=prompt_text,
                    output=prev_output,
                    model=serving_model,
                    steps_log=log,
                )
                preview = prev_output.strip()[:700]
                msg_lines = [
                    f"[Hermes · {job['name']}] WAITING INPUT (run {run_id})",
                    prompt_text[:400],
                ]
                if preview:
                    msg_lines.append(f"\n{preview}")
                msg_lines.append(f"\n/approve {run_id}\n/reply {run_id} <text>\n/reject {run_id}")
                await _notify_telegram("\n".join(msg_lines))
                return paused

            attempt = 0
            step_start = time.time()
            while True:
                attempt += 1
                try:
                    out, model_used = await asyncio.wait_for(_run_step(state, job, step, prev_output), timeout=timeout)
                    if model_used:
                        serving_model = model_used
                    prev_output = out
                    log.append({
                        "step": idx,
                        "type": step["type"],
                        "status": "ok",
                        "attempts": attempt,
                        "duration_ms": int((time.time() - step_start) * 1000),
                        "output": out[:1000],
                    })
                    break
                except Exception as exc:  # noqa: BLE001
                    if attempt <= max_retries:
                        await asyncio.sleep(min(2.0 * attempt, 5.0))
                        continue
                    log.append({
                        "step": idx,
                        "type": step["type"],
                        "status": "error",
                        "attempts": attempt,
                        "duration_ms": int((time.time() - step_start) * 1000),
                        "error": str(exc)[:500],
                    })
                    raise

        finished = store.finish_run(
            run_id,
            status="completed",
            output=prev_output,
            model=serving_model,
            steps_log=log,
        )
        if state.memory_enabled and prev_output.strip():
            await state.memory.record_exchange(
                job["session_id"],
                f"[job:{job['name']}] ({trigger})",
                prev_output[:MAX_OUTPUT_CHARS],
                {"source": "job", "job_id": job["id"], "run_id": run_id, "model": serving_model},
            )
        if int(job.get("notify_telegram") or 0) == 1:
            preview = prev_output.strip()[:1200]
            await _notify_telegram(f"[Hermes · {job['name']}] OK\n\n{preview}")
        return finished
    except Exception as exc:  # noqa: BLE001
        err_text = f"{type(exc).__name__}: {exc}"
        finished = store.finish_run(
            run_id,
            status="failed",
            output=prev_output,
            error=err_text,
            model=serving_model,
            steps_log=log,
        )
        if int(job.get("notify_telegram") or 0) in (1, 2):
            await _notify_telegram(f"[Hermes · {job['name']}] FAILED\n{err_text[:600]}")
        return finished


async def execute_job(state: GatewayState, job: dict[str, Any], *, trigger: str = "manual") -> dict[str, Any]:
    """Execute all steps of a job sequentially, pausing at any `wait_input` gate."""
    store = state.jobs
    if trigger == "schedule" and store.has_active_run(job["id"]):
        store.mark_scheduled_advance(job)
        skipped = store.create_run(job, trigger=trigger, status="skipped")
        return store.finish_run(skipped["id"], status="skipped", error="skipped: previous run still active")

    if trigger == "schedule":
        store.mark_scheduled_advance(job)
    else:
        with closing(store._connect()) as conn:
            conn.execute("UPDATE jobs SET last_run_at = ?, updated_at = ? WHERE id = ?", (time.time(), time.time(), job["id"]))
            conn.commit()

    run = store.create_run(job, trigger=trigger, status="running")
    return await _execute_steps_from(state, job, run["id"], trigger=trigger)


async def resume_run(
    state: GatewayState,
    run_id: str,
    *,
    reply: str = "",
    approve: bool = True,
    actor: str = "ui",
) -> dict[str, Any]:
    """Resume or reject a paused `waiting_input` run from either Web UI or Telegram."""
    store = state.jobs
    claimed = store.claim_waiting_run(run_id)
    job = store.get_job(claimed["job_id"])
    if not job:
        return store.finish_run(run_id, status="failed", error=f"parent job '{claimed['job_id']}' no longer exists")

    log = list(claimed.get("steps_log") or [])
    clean_reply = reply.strip()
    if not approve:
        log.append({
            "step": int(claimed.get("current_step") or 0),
            "type": "wait_input",
            "status": "cancelled",
            "attempts": 1,
            "duration_ms": 0,
            "error": f"rejected by {actor}" + (f": {clean_reply}" if clean_reply else ""),
        })
        cancelled = store.finish_run(
            run_id,
            status="cancelled",
            output=claimed.get("output") or "",
            error=f"rejected by {actor}" + (f": {clean_reply}" if clean_reply else ""),
            model=claimed.get("model"),
            steps_log=log,
        )
        if int(job.get("notify_telegram") or 0) in (1, 2):
            await _notify_telegram(f"[Hermes · {job['name']}] CANCELLED by {actor} (run {run_id})")
        return cancelled

    log.append({
        "step": int(claimed.get("current_step") or 0),
        "type": "wait_input",
        "status": "ok",
        "attempts": 1,
        "duration_ms": 0,
        "output": f"[{actor}] {clean_reply or 'approved'}"[:500],
    })
    prev = claimed.get("output") or ""
    if clean_reply:
        prev = f"{prev}\n\n[User input ({actor})]: {clean_reply}" if prev else clean_reply

    return await _execute_steps_from(
        state,
        job,
        run_id,
        trigger=f"{claimed['trigger']}:resumed({actor})",
        start_index=int(claimed.get("current_step") or 0),
        prev_output=prev,
        serving_model=claimed.get("model"),
        steps_log=log,
    )


class JobScheduler:
    """Background asyncio loop that expires stale waits and triggers due jobs every `poll_seconds`."""

    def __init__(self, state: GatewayState, poll_seconds: float = 15.0) -> None:
        self.state = state
        self.poll_seconds = poll_seconds
        self._task: asyncio.Task[Any] | None = None

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._loop(), name="lagrantic-job-scheduler")

    async def stop(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None

    async def _loop(self) -> None:
        while True:
            try:
                expired = self.state.jobs.expire_stale_waiting_runs()
                if expired:
                    logger.info("expired %d stale waiting_input job run(s)", expired)
                for job in self.state.jobs.due_jobs():
                    self.state.spawn(execute_job(self.state, job, trigger="schedule"))
            except Exception:  # noqa: BLE001
                logger.exception("job scheduler tick failed")
            await asyncio.sleep(self.poll_seconds)
