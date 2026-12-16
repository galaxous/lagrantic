"""Admin endpoints: usage and budget reports, the model chain, and live changes to both.

Every route needs the `admin` scope. Keys for clients or workers normally hold only `models` and
`memory:*`; admin is granted explicitly (`magent key create <name> --scopes ...,admin`).

Changes are stored as runtime overrides (see server/overrides.py) and take effect on the next request.
config.yaml is never rewritten. Every call is written to the audit log with the key name and path.
"""
from __future__ import annotations

import asyncio
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from middle_agentic.backup import BackupError, create_backup, list_backups, schedule_status
from middle_agentic.config import TierConfig
from middle_agentic.providers.chain import UnknownModelError
from middle_agentic.server.api_keys import ApiKeyError
from middle_agentic.server.audit import AuditLog
from middle_agentic.server.auth import require_scopes
from middle_agentic.server.jobs import JobConflictError, JobError, execute_job, resume_run
from middle_agentic.server.overrides import OverrideError
from middle_agentic.server.state import GatewayState, get_state
from middle_agentic.server.usage import UsageLedger

router = APIRouter(prefix="/admin", dependencies=[Depends(require_scopes("admin"))])


class ModelCreate(BaseModel):
    """Runtime tier added without editing config.yaml."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    tier: Literal["free", "local", "paid", "custom"] = "custom"
    runtime: str = Field(min_length=1)
    model: str = Field(min_length=1)
    api_base: str | None = None
    api_key_env: str | None = None
    timeout: float | None = Field(default=None, gt=0)
    price_in: float | None = Field(default=None, ge=0)
    price_out: float | None = Field(default=None, ge=0)
    max_concurrency: int | None = Field(default=None, ge=0)
    queue_wait: float = Field(default=30.0, ge=0)
    daily_request_cap: int | None = Field(default=None, ge=0)
    reset_tz: str | None = None
    cooldown_seconds: float = Field(default=900.0, ge=0)
    supports_tools: bool | None = None
    context_window: int | None = Field(default=None, ge=0)


class ModelPatch(BaseModel):
    """Only the fields present in the request body are changed."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool | None = None
    model: str | None = None
    timeout: float | None = Field(default=None, gt=0)
    price_in: float | None = Field(default=None, ge=0)
    price_out: float | None = Field(default=None, ge=0)
    max_concurrency: int | None = Field(default=None, ge=0)
    queue_wait: float | None = Field(default=None, ge=0)


class OrderBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    names: list[str] = Field(min_length=1)


class BudgetPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    daily_usd: float | None = Field(default=None, ge=0)
    on_exceed: str | None = Field(default=None, pattern="^(downgrade|block)$")


class KeyBudgetPatch(BaseModel):
    """Per-key cap. Give daily_usd and/or on_exceed, or clear=true to fall back to the gateway-wide budget."""

    model_config = ConfigDict(extra="forbid")

    daily_usd: float | None = Field(default=None, gt=0)
    on_exceed: str | None = Field(default=None, pattern="^(downgrade|block)$")
    clear: bool = False


def _known_names(state: GatewayState) -> set[str]:
    return {config.name for config in state.router.all_configs()}


def _require_known(state: GatewayState, name: str) -> None:
    if name not in _known_names(state):
        raise HTTPException(status_code=404, detail=f"no tier named '{name}'")


def _bad_request(exc: OverrideError) -> HTTPException:
    return HTTPException(status_code=400, detail=str(exc))


# -- reports -----------------------------------------------------------------------------
@router.get("/backups")
async def backups_status() -> dict[str, Any]:
    return {"schedule": schedule_status(), "data": list_backups()}


@router.post("/backups", status_code=201)
async def backups_create(request: Request) -> dict[str, Any]:
    state = get_state(request)
    try:
        result = await asyncio.to_thread(create_backup, state.settings.memory.resolved_db_path())
    except BackupError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result.as_dict()


@router.get("/audit")
async def audit_log(
    request: Request,
    key: str | None = Query(default=None),
    hours: float = Query(default=24, ge=0.1, le=720),
    limit: int = Query(default=100, ge=1, le=500),
) -> dict[str, Any]:
    state = get_state(request)
    return {"data": AuditLog(state.settings.memory.resolved_db_path()).query(key=key, hours=hours, limit=limit)}


@router.get("/usage")
async def usage(
    request: Request,
    by: str = Query(default="tier", pattern="^(tier|key|job|day)$"),
    days: int = Query(default=1, ge=1, le=366),
) -> dict[str, Any]:
    state = get_state(request)
    return {"by": by, "days": days, "data": state.usage.summary(by, days)}


@router.get("/memory/stats")
async def memory_stats(
    request: Request,
    days: int = Query(default=7, ge=1, le=366),
) -> dict[str, Any]:
    state = get_state(request)
    return {"days": days, "data": await state.memory.context_stats(days)}


@router.get("/budget")
async def budget(request: Request, key: str | None = Query(default=None)) -> dict[str, Any]:
    """Gateway-wide budget, or one key's budget and spend when ?key=NAME is given."""
    return _budget_report(get_state(request), key)


def _budget_report(state: GatewayState, key: str | None = None) -> dict[str, Any]:
    today = UsageLedger.today()
    daily, on_exceed = state.budget_policy()
    report: dict[str, Any] = {
        "day": today,
        "daily_usd": daily,  # 0 means no cap
        "spent_usd": round(state.usage.spent_on(today), 6),
        "reserved_usd": round(state.reservations.reserved(), 6),
        "on_exceed": on_exceed,
        "source": "runtime" if state.overrides.budget() else "config",
    }
    if key is not None:
        key_daily, key_on_exceed = state.keys.budget_for(key)
        report = {
            "day": today,
            "key": key,
            "key_budget_usd": key_daily,  # None = the gateway-wide budget applies to this key
            "key_on_exceed": key_on_exceed,
            "effective_daily_usd": key_daily if key_daily is not None else daily,
            "effective_on_exceed": key_on_exceed or on_exceed,
            "spent_usd": round(state.usage.spent_on(today, key), 6),
            "reserved_usd": round(state.reservations.reserved(key), 6),
        }
    return report


class KeyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    scopes: list[str] | None = None
    expires_days: float | None = Field(default=None, gt=0)


@router.get("/keys")
async def list_keys(request: Request) -> dict[str, Any]:
    return {"data": get_state(request).keys.list()}


@router.post("/keys", status_code=201)
async def create_key(body: KeyCreate, request: Request) -> dict[str, Any]:
    state = get_state(request)
    try:
        token = state.keys.create(body.name, scopes=body.scopes, expires_days=body.expires_days)
    except ApiKeyError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return {"name": body.name, "token": token}


@router.delete("/keys/{name}")
async def revoke_key(name: str, request: Request) -> dict[str, Any]:
    if not get_state(request).keys.revoke(name):
        raise HTTPException(status_code=404, detail=f"no active key named '{name}'")
    return {"name": name, "revoked": True}


@router.put("/keys/{name}/budget")
async def set_key_budget(name: str, body: KeyBudgetPatch, request: Request) -> dict[str, Any]:
    state = get_state(request)
    try:
        changed = state.keys.set_budget(name, body.daily_usd, body.on_exceed, clear=body.clear)
    except ApiKeyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not changed:
        raise HTTPException(status_code=404, detail=f"no active key named '{name}'")
    return await set_key_budget_report(state, name)


async def set_key_budget_report(state: GatewayState, name: str) -> dict[str, Any]:
    daily, on_exceed = state.keys.budget_for(name)
    return {"key": name, "key_budget_usd": daily, "key_on_exceed": on_exceed}


@router.get("/models")
async def models(request: Request) -> dict[str, Any]:
    state = get_state(request)
    overrides = state.overrides.tier_overrides()
    order = state.overrides.order()
    added_names = {tier.name for tier in state.overrides.added_tiers()}
    live = {tier["name"]: tier for tier in await state.router.describe()}
    position = {name: index for index, name in enumerate(order)}

    rows: list[dict[str, Any]] = []
    for config in state.router.all_configs():
        name = config.name
        change = overrides.get(name, {})
        enabled = change.get("enabled", True)
        entry: dict[str, Any] = {
            "name": name,
            "tier": config.tier,
            "runtime": config.runtime,
            "model": change.get("model", config.model),
            "api_base": config.api_base,
            "source": "runtime" if name in added_names else "config",
            "enabled": enabled,
            "position": position.get(name),
            "timeout": change.get("timeout", config.timeout),
            "price_in": change.get("price_in", config.price_in),
            "price_out": change.get("price_out", config.price_out),
            "max_concurrency": change.get("max_concurrency", config.max_concurrency),
            "queue_wait": change.get("queue_wait", config.queue_wait),
            "overridden": name in overrides or name in position,
            "in_flight": state.router.in_flight(name),
        }
        if name in live and enabled:
            entry["available"] = live[name]["available"]
            entry["reason"] = live[name]["reason"]
        else:
            entry["available"] = None
            entry["reason"] = "disabled" if not enabled else "not in chain"
        rows.append(entry)
    rows.sort(key=lambda row: (row["position"] is None, row["position"] or 0))
    return {"data": rows, "order": order}


# -- live changes ------------------------------------------------------------------------
@router.post("/models", status_code=201)
async def create_model(body: ModelCreate, request: Request) -> dict[str, Any]:
    state = get_state(request)
    name = body.name.strip()
    if name in _known_names(state):
        raise HTTPException(status_code=409, detail=f"tier '{name}' already exists")
    try:
        saved = state.overrides.add_tier(TierConfig.model_validate(body.model_dump()))
    except OverrideError as exc:
        raise _bad_request(exc) from exc
    return {"name": saved.name, "tier": saved.model_dump(), "source": "runtime"}


@router.delete("/models/order")
async def clear_order(request: Request) -> dict[str, Any]:
    state = get_state(request)
    return {"reset": state.overrides.clear_order()}


@router.post("/models/{name}/test")
async def test_model(name: str, request: Request) -> dict[str, Any]:
    """One short request straight to the tier (no chain, budget or queue). Costs a little and is recorded."""
    state = get_state(request)
    _require_known(state, name)
    try:
        return await state.router.probe(name)
    except UnknownModelError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.delete("/models/{name}")
async def reset_or_remove_model(
    name: str, request: Request, remove: bool = Query(default=False)
) -> dict[str, Any]:
    state = get_state(request)
    _require_known(state, name)
    if state.overrides.has_added_tier(name):
        return {"name": name, "removed": state.overrides.remove_tier(name), "reset": True}
    if remove:
        raise HTTPException(
            status_code=400,
            detail=f"tier '{name}' is defined in config.yaml and cannot be removed; use disable instead",
        )
    return {"name": name, "reset": state.overrides.clear_tier(name)}


@router.patch("/models/{name}")
async def patch_model(name: str, body: ModelPatch, request: Request) -> dict[str, Any]:
    state = get_state(request)
    _require_known(state, name)
    changes = body.model_dump(exclude_unset=True)
    try:
        state.overrides.set_tier(name, changes)
    except OverrideError as exc:
        raise _bad_request(exc) from exc
    return {"name": name, "override": state.overrides.tier_overrides().get(name, {})}


@router.put("/models/order")
async def set_order(body: OrderBody, request: Request) -> dict[str, Any]:
    state = get_state(request)
    for name in body.names:
        _require_known(state, name)
    try:
        state.overrides.set_order(body.names)  # rejects duplicates before anything is saved
    except OverrideError as exc:
        raise _bad_request(exc) from exc
    return {"order": body.names}


@router.delete("/overrides")
async def clear_all(request: Request) -> dict[str, Any]:
    """Back to config.yaml for every tier and the order. The budget override is kept; see DELETE /admin/budget."""
    state = get_state(request)
    return {"tiers_reset": state.overrides.clear_all_tiers(), "order_reset": state.overrides.clear_order()}


@router.put("/budget")
async def set_budget(body: BudgetPatch, request: Request) -> dict[str, Any]:
    state = get_state(request)
    try:
        state.overrides.set_budget(daily_usd=body.daily_usd, on_exceed=body.on_exceed)
    except OverrideError as exc:
        raise _bad_request(exc) from exc
    return _budget_report(state)


@router.delete("/budget")
async def clear_budget(request: Request) -> dict[str, Any]:
    state = get_state(request)
    state.overrides.clear_budget()
    return _budget_report(state)


# -- scheduled jobs & orchestration ------------------------------------------------------
class JobCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=500)
    schedule_kind: Literal["manual", "interval", "cron"] = "manual"
    schedule_value: str = Field(default="", max_length=120)
    steps: list[dict[str, Any]] = Field(min_length=1, max_length=5)
    session_id: str | None = Field(default=None, max_length=120)
    model: str | None = Field(default=None, max_length=120)
    timeout_seconds: float = Field(default=120.0, ge=5.0, le=600.0)
    max_retries: int = Field(default=1, ge=0, le=5)
    notify_telegram: int = Field(default=0, ge=0, le=2)
    enabled: bool = True


class JobPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=500)
    schedule_kind: Literal["manual", "interval", "cron"] | None = None
    schedule_value: str | None = Field(default=None, max_length=120)
    steps: list[dict[str, Any]] | None = Field(default=None, min_length=1, max_length=5)
    session_id: str | None = Field(default=None, max_length=120)
    model: str | None = Field(default=None, max_length=120)
    timeout_seconds: float | None = Field(default=None, ge=5.0, le=600.0)
    max_retries: int | None = Field(default=None, ge=0, le=5)
    notify_telegram: int | None = Field(default=None, ge=0, le=2)
    enabled: bool | None = None


@router.get("/jobs")
async def list_jobs(request: Request) -> dict[str, Any]:
    state = get_state(request)
    return {"data": state.jobs.list_jobs()}


@router.post("/jobs", status_code=201)
async def create_job(body: JobCreate, request: Request) -> dict[str, Any]:
    state = get_state(request)
    try:
        return state.jobs.create_job(**body.model_dump())
    except JobError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class JobResumeBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reply: str = Field(default="", max_length=10_000)
    approve: bool = True
    actor: str = Field(default="ui", max_length=40)


@router.get("/jobs/runs")
async def list_all_job_runs(
    request: Request,
    job_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    state = get_state(request)
    return {"data": state.jobs.list_runs(job_id=job_id, status=status, limit=limit)}


@router.post("/jobs/runs/{run_id}/resume")
async def resume_job_run(run_id: str, body: JobResumeBody, request: Request) -> dict[str, Any]:
    state = get_state(request)
    try:
        return await resume_run(state, run_id, reply=body.reply, approve=body.approve, actor=body.actor)
    except JobConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except JobError as exc:
        status = 404 if str(exc).startswith("no run ") else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc


@router.post("/jobs/runs/{run_id}/cancel")
async def cancel_job_run(run_id: str, request: Request, body: JobResumeBody | None = None) -> dict[str, Any]:
    state = get_state(request)
    reason = body.reply if body else ""
    actor = body.actor if body else "ui"
    try:
        return await resume_run(state, run_id, reply=reason, approve=False, actor=actor)
    except JobConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except JobError as exc:
        status = 404 if str(exc).startswith("no run ") else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc


@router.patch("/jobs/{job_id}")
async def patch_job(job_id: str, body: JobPatch, request: Request) -> dict[str, Any]:
    state = get_state(request)
    try:
        return state.jobs.update_job(job_id, body.model_dump(exclude_unset=True))
    except JobError as exc:
        status = 404 if str(exc).startswith("no job ") else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc


@router.delete("/jobs/{job_id}")
async def delete_job(job_id: str, request: Request) -> dict[str, Any]:
    state = get_state(request)
    if not state.jobs.delete_job(job_id):
        raise HTTPException(status_code=404, detail=f"no job '{job_id}'")
    return {"deleted": True, "id": job_id}


@router.post("/jobs/{job_id}/run")
async def run_job_now(job_id: str, request: Request) -> dict[str, Any]:
    state = get_state(request)
    job = state.jobs.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"no job '{job_id}'")
    return await execute_job(state, job, trigger="manual")
