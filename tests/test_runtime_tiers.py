"""Runtime tier creation and removal without restarting or editing config.yaml."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from middle_agentic.cli import main as cli_main
from middle_agentic.config import Settings
from middle_agentic.server.api_keys import ApiKeyStore
from middle_agentic.server.app import create_app

from conftest import API_KEY, FakeLLM

ADMIN_KEY = "mag_admin_runtime_tiers_0123456789"


def bearer(key: str = ADMIN_KEY) -> dict[str, str]:
    return {"Authorization": f"Bearer {key}", "X-Memory": "off"}


@pytest.fixture
def admin_settings(settings: Settings) -> Settings:
    store = ApiKeyStore(settings.memory.resolved_db_path())
    store.create("admin-test", scopes="admin,models,memory:read,memory:write", value=ADMIN_KEY)
    return settings


def test_add_use_reorder_and_remove_runtime_tier(
    admin_settings: Settings, fake_llm: FakeLLM, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    with TestClient(create_app(admin_settings)) as client:
        created = client.post(
            "/admin/models",
            json={
                "name": "minipc-qwen",
                "tier": "local",
                "runtime": "openai",
                "model": "qwen2.5:14b",
                "api_base": "http://minipc:11434/v1",
                "max_concurrency": 2,
            },
            headers=bearer(),
        )
        assert created.status_code == 201
        assert created.json()["source"] == "runtime"

        # Visible in GET /admin/models with source=runtime and api_base
        rows = {row["name"]: row for row in client.get("/admin/models", headers=bearer()).json()["data"]}
        assert "minipc-qwen" in rows
        assert rows["minipc-qwen"]["source"] == "runtime"
        assert rows["minipc-qwen"]["api_base"] == "http://minipc:11434/v1"

        # Immediately callable via /v1/chat/completions
        reply = client.post(
            "/v1/chat/completions",
            json={"model": "minipc-qwen", "messages": [{"role": "user", "content": "hi"}]},
            headers=bearer(API_KEY),
        )
        assert reply.status_code == 200
        assert reply.headers["x-gateway-tier-name"] == "minipc-qwen"

        # Can be placed first in the chain order and patched
        assert client.put("/admin/models/order", json={"names": ["minipc-qwen", "primary"]}, headers=bearer()).status_code == 200
        assert client.patch("/admin/models/minipc-qwen", json={"timeout": 45}, headers=bearer()).status_code == 200

        # Removing it cleans up the tier, its override, and its order entry
        removed = client.delete("/admin/models/minipc-qwen", params={"remove": "true"}, headers=bearer())
        assert removed.status_code == 200
        assert removed.json()["removed"] is True

        after = client.get("/admin/models", headers=bearer()).json()
        assert "minipc-qwen" not in {row["name"] for row in after["data"]}
        assert "minipc-qwen" not in after["order"]


def test_runtime_tier_validation_and_config_tier_protection(admin_settings: Settings, fake_llm: FakeLLM) -> None:
    with TestClient(create_app(admin_settings)) as client:
        # Duplicate of config.yaml tier -> 409
        dup = client.post(
            "/admin/models",
            json={"name": "primary", "runtime": "openai", "model": "gpt-test"},
            headers=bearer(),
        )
        assert dup.status_code == 409

        # Reserved name -> 400
        reserved = client.post(
            "/admin/models",
            json={"name": "auto", "runtime": "openai", "model": "gpt-test"},
            headers=bearer(),
        )
        assert reserved.status_code == 400

        # Unknown runtime -> 400
        bad_rt = client.post(
            "/admin/models",
            json={"name": "custom-1", "runtime": "unknown-rt", "model": "m"},
            headers=bearer(),
        )
        assert bad_rt.status_code == 400

        # Cannot remove a config.yaml tier
        cannot_remove = client.delete("/admin/models/primary", params={"remove": "true"}, headers=bearer())
        assert cannot_remove.status_code == 400


def test_cli_models_add_and_remove(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    calls: list[tuple[str, tuple, dict]] = []

    class FakeClient:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def add_model(self, *args, **kwargs):
            calls.append(("add_model", args, kwargs))
            return {"name": args[0], "source": "runtime"}

        def remove_model(self, name):
            calls.append(("remove_model", (name,), {}))
            return {"name": name, "removed": True}

    monkeypatch.setattr("middle_agentic.cli._client", lambda args: FakeClient())
    assert cli_main([
        "models", "add", "minipc-qwen",
        "--runtime", "ollama",
        "--model", "qwen2.5:14b",
        "--tier", "local",
        "--api-base", "http://minipc:11434",
        "--concurrency", "2",
    ]) == 0
    assert "added runtime tier minipc-qwen" in capsys.readouterr().out
    assert calls[0][0] == "add_model"
    assert calls[0][1] == ("minipc-qwen",)
    assert calls[0][2]["api_base"] == "http://minipc:11434"
    assert calls[0][2]["max_concurrency"] == 2

    assert cli_main(["models", "remove", "minipc-qwen"]) == 0
    assert "removed runtime tier minipc-qwen" in capsys.readouterr().out
    assert calls[1] == ("remove_model", ("minipc-qwen",), {})
