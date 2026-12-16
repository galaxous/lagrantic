"""Tests for SQLite-backed recurring jobs, cron parser, linear steps, and /admin/jobs API."""
from __future__ import annotations

import datetime as _dt

import pytest
from fastapi.testclient import TestClient

from middle_agentic.config import Settings
from middle_agentic.server.api_keys import ApiKeyStore
from middle_agentic.server.app import create_app
from middle_agentic.server.jobs import JobError, execute_job, next_cron_time, validate_steps

from conftest import FakeLLM

ADMIN_KEY = "mag_admin_jobs_test_0123456789"


def _headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {ADMIN_KEY}"}


@pytest.fixture
def admin_settings(settings: Settings) -> Settings:
    ApiKeyStore(settings.memory.resolved_db_path()).create(
        "admin-jobs", scopes="admin,models,memory:read,memory:write", value=ADMIN_KEY
    )
    return settings


def test_cron_parser_and_validation() -> None:
    base = _dt.datetime(2026, 12, 16, 8, 0, 0).timestamp()
    nxt = next_cron_time("30 8 * * *", after=base)
    nxt_dt = _dt.datetime.fromtimestamp(nxt)
    assert (nxt_dt.hour, nxt_dt.minute) == (8, 30)

    every_15 = next_cron_time("*/15 * * * *", after=base)
    assert _dt.datetime.fromtimestamp(every_15).minute == 15

    with pytest.raises(JobError):
        next_cron_time("bad cron")

    with pytest.raises(JobError):
        validate_steps([{"type": "gh_safe", "args": ["pr", "create", "--fill"]}])

    ok = validate_steps([{"type": "gh_safe", "args": ["pr", "list", "--repo", "galaxous/lagrantic"]}])
    assert ok[0]["type"] == "gh_safe"


def test_admin_jobs_crud_and_multistep_run(admin_settings: Settings, fake_llm: FakeLLM) -> None:
    fake_llm.behaviour["openai/m-primary"] = "Health looks great!"
    with TestClient(create_app(admin_settings)) as client:
        created = client.post(
            "/admin/jobs",
            json={
                "name": "morning-health",
                "description": "Check gateway health and summarize",
                "schedule_kind": "cron",
                "schedule_value": "30 8 * * *",
                "steps": [
                    {"type": "health"},
                    {"type": "llm", "prompt": "Summarize this health JSON:\n{{prev}}"},
                ],
                "notify_telegram": 0,
            },
            headers=_headers(),
        )
        assert created.status_code == 201, created.text
        job = created.json()
        assert job["name"] == "morning-health"
        assert job["session_id"] == "job:morning-health"
        assert job["next_run_at"] is not None

        # Run manually -> executes health then llm with {{prev}}
        run = client.post(f"/admin/jobs/{job['id']}/run", headers=_headers())
        assert run.status_code == 200, run.text
        body = run.json()
        assert body["status"] == "completed"
        assert body["output"] == "Health looks great!"
        assert len(body["steps_log"]) == 2
        assert body["steps_log"][0]["type"] == "health"
        assert body["steps_log"][1]["type"] == "llm"
        # Verify {{prev}} actually injected the health JSON into the LLM prompt
        assert "models_ready" in fake_llm.calls[-1]["messages"][-1]["content"]

        # Verify output was persisted to graph memory under job:morning-health
        graph = client.get("/v1/memory/sessions/job:morning-health", headers=_headers())
        assert graph.status_code == 200
        contents = [n["content"] for n in graph.json()["nodes"]]
        assert any("Health looks great!" in c for c in contents)

        # Runs endpoint lists the run
        runs = client.get("/admin/jobs/runs", params={"job_id": job["id"]}, headers=_headers())
        assert runs.status_code == 200
        assert len(runs.json()["data"]) == 1

        # Patch disables job and clears next_run_at
        patched = client.patch(f"/admin/jobs/{job['id']}", json={"enabled": False}, headers=_headers())
        assert patched.status_code == 200
        assert patched.json()["enabled"] is False
        assert patched.json()["next_run_at"] is None

        # Delete cleans up job
        deleted = client.delete(f"/admin/jobs/{job['id']}", headers=_headers())
        assert deleted.status_code == 200
        assert client.get("/admin/jobs", headers=_headers()).json()["data"] == []


@pytest.mark.asyncio
async def test_scheduled_run_skips_overlap(admin_settings: Settings, fake_llm: FakeLLM) -> None:
    app = create_app(admin_settings)
    state = app.state.gateway
    await state.memory.initialize()
    job = state.jobs.create_job(
        name="overlap-check",
        schedule_kind="interval",
        schedule_value="60",
        steps=[{"type": "health"}],
    )
    # Simulate an already-running execution
    state.jobs.create_run(job, trigger="schedule", status="running")
    skipped = await execute_job(state, job, trigger="schedule")
    assert skipped["status"] == "skipped"
    assert "still active" in (skipped["error"] or "")


def test_wait_input_pause_resume_conflict_and_reject(admin_settings: Settings, fake_llm: FakeLLM) -> None:
    fake_llm.behaviour["openai/m-primary"] = "Final approved report!"
    with TestClient(create_app(admin_settings)) as client:
        created = client.post(
            "/admin/jobs",
            json={
                "name": "gated-report",
                "schedule_kind": "manual",
                "steps": [
                    {"type": "health"},
                    {"type": "wait_input", "prompt": "Proceed with summary?"},
                    {"type": "llm", "prompt": "Generate report from:\n{{prev}}"},
                ],
            },
            headers=_headers(),
        )
        assert created.status_code == 201
        job = created.json()

        # Run pauses at step #2 wait_input
        paused = client.post(f"/admin/jobs/{job['id']}/run", headers=_headers())
        assert paused.status_code == 200
        run = paused.json()
        assert run["status"] == "waiting_input"
        assert run["wait_prompt"] == "Proceed with summary?"
        assert run["current_step"] == 2
        assert run["expires_at"] is not None

        # Pending filter lists this run
        pending = client.get("/admin/jobs/runs", params={"status": "waiting_input"}, headers=_headers())
        assert pending.status_code == 200
        assert [r["id"] for r in pending.json()["data"]] == [run["id"]]

        # Resume with custom reply -> runs step #3 llm with user input injected
        resumed = client.post(
            f"/admin/jobs/runs/{run['id']}/resume",
            json={"approve": True, "reply": "Keep it short", "actor": "telegram"},
            headers=_headers(),
        )
        assert resumed.status_code == 200, resumed.text
        done = resumed.json()
        assert done["status"] == "completed"
        assert done["output"] == "Final approved report!"
        assert "Keep it short" in fake_llm.calls[-1]["messages"][-1]["content"]

        # Second resume attempt on already-completed run returns 409 Conflict
        dup = client.post(
            f"/admin/jobs/runs/{run['id']}/resume",
            json={"approve": True, "reply": "", "actor": "ui"},
            headers=_headers(),
        )
        assert dup.status_code == 409

        # Second run -> reject/cancel
        paused2 = client.post(f"/admin/jobs/{job['id']}/run", headers=_headers()).json()
        assert paused2["status"] == "waiting_input"
        cancelled = client.post(
            f"/admin/jobs/runs/{paused2['id']}/cancel",
            json={"reply": "not needed", "actor": "ui"},
            headers=_headers(),
        )
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "cancelled"
        assert "not needed" in (cancelled.json()["error"] or "")


def test_wait_input_expiry(admin_settings: Settings) -> None:
    app = create_app(admin_settings)
    store = app.state.gateway.jobs
    job = store.create_job(name="expiring-job", steps=[{"type": "wait_input", "prompt": "hi"}])
    run = store.create_run(job, trigger="manual", status="running")
    store.pause_run(run["id"], next_step=1, wait_prompt="hi", ttl_seconds=-1.0)
    expired = store.expire_stale_waiting_runs()
    assert expired == 1
    assert store.get_run(run["id"])["status"] == "expired"
