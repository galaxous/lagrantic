"""Estimated budget reservations: prevent concurrent bursts and oversized requests from slipping past the daily cap."""
from __future__ import annotations

import asyncio
from typing import Any

import httpx
import litellm
import pytest
from fastapi.testclient import TestClient

from middle_agentic.config import Settings
from middle_agentic.server.api_keys import ApiKeyStore
from middle_agentic.server.app import create_app

from conftest import API_KEY, FakeLLM

ADMIN_KEY = "mag_admin_res_tests_only_0123456789"


def bearer(key: str = API_KEY) -> dict[str, str]:
    return {"Authorization": f"Bearer {key}", "X-Memory": "off"}


@pytest.fixture
def priced(settings: Settings) -> Settings:
    # 100 USD / 1M tokens so 512 default output tokens ~= $0.0512 per call.
    settings.chain[2] = settings.chain[2].model_copy(update={"price_in": 100.0, "price_out": 100.0})
    store = ApiKeyStore(settings.memory.resolved_db_path())
    store.create("admin-test", scopes="admin,models,memory:read,memory:write", value=ADMIN_KEY)
    return settings


def test_oversized_single_request_is_blocked_before_provider_call(priced: Settings, fake_llm: FakeLLM) -> None:
    priced.budget.daily_usd = 0.05
    priced.budget.on_exceed = "block"
    with TestClient(create_app(priced)) as client:
        # max_tokens=1000 at $100/1M => $0.10 estimated > $0.05 daily cap
        response = client.post(
            "/v1/chat/completions",
            json={"model": "paid", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 1000},
            headers=bearer(),
        )
    assert response.status_code == 429
    assert response.headers["x-gateway-budget"] == "blocked"
    assert fake_llm.calls == []


def test_oversized_request_downgrades_to_free_tier_when_configured(priced: Settings, fake_llm: FakeLLM) -> None:
    priced.budget.daily_usd = 0.05
    priced.budget.on_exceed = "downgrade"
    with TestClient(create_app(priced)) as client:
        response = client.post(
            "/v1/chat/completions",
            json={"model": "auto", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 1000},
            headers=bearer(),
        )
    assert response.status_code == 200
    assert response.headers["x-gateway-budget"] == "downgraded"
    assert response.headers["x-gateway-tier-name"] == "primary"


@pytest.mark.asyncio
async def test_concurrent_paid_requests_cannot_slip_past_cap_together(
    priced: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    priced.budget.daily_usd = 0.08  # fits one default paid call (~$0.0513), NOT two (~$0.1026)
    priced.budget.on_exceed = "block"

    started = asyncio.Event()
    release = asyncio.Event()
    calls: list[dict[str, Any]] = []

    async def slow_completion(**kwargs: Any) -> Any:
        calls.append(kwargs)
        started.set()
        await release.wait()
        return litellm.ModelResponse(
            model=kwargs["model"],
            choices=[{"index": 0, "message": {"role": "assistant", "content": "ok"}, "finish_reason": "stop"}],
            usage={"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
        )

    monkeypatch.setattr(litellm, "acompletion", slow_completion)
    app = create_app(priced)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            first_task = asyncio.create_task(
                client.post(
                    "/v1/chat/completions",
                    json={"model": "paid", "messages": [{"role": "user", "content": "hi"}]},
                    headers=bearer(),
                )
            )
            await started.wait()

            # While the first request is in flight, /admin/budget shows the reservation...
            report = (await client.get("/admin/budget", headers=bearer(ADMIN_KEY))).json()
            assert report["reserved_usd"] > 0.04

            # ...and a second concurrent paid request is blocked before calling the provider.
            second = await client.post(
                "/v1/chat/completions",
                json={"model": "paid", "messages": [{"role": "user", "content": "hi"}]},
                headers=bearer(),
            )
            assert second.status_code == 429
            assert second.headers["x-gateway-budget"] == "blocked"
            assert len(calls) == 1

            release.set()
            first = await first_task
            assert first.status_code == 200

            # Once finished, reservation is released.
            after = (await client.get("/admin/budget", headers=bearer(ADMIN_KEY))).json()
            assert after["reserved_usd"] == 0.0


def test_reservation_is_released_when_provider_fails(priced: Settings, fake_llm: FakeLLM) -> None:
    priced.budget.daily_usd = 0.10
    fake_llm.behaviour["openai/m-paid"] = RuntimeError("boom")
    with TestClient(create_app(priced)) as client:
        failed = client.post(
            "/v1/chat/completions",
            json={"model": "paid", "messages": [{"role": "user", "content": "hi"}]},
            headers=bearer(),
        )
        assert failed.status_code == 503
        report = client.get("/admin/budget", headers=bearer(ADMIN_KEY)).json()
    assert report["reserved_usd"] == 0.0


def test_reservation_is_released_after_stream_finishes(priced: Settings, fake_llm: FakeLLM) -> None:
    priced.budget.daily_usd = 0.10
    with TestClient(create_app(priced)) as client:
        response = client.post(
            "/v1/chat/completions",
            json={"model": "paid", "messages": [{"role": "user", "content": "hi"}], "stream": True},
            headers=bearer(),
        )
        assert response.status_code == 200
        assert "[DONE]" in response.text
        report = client.get("/admin/budget", headers=bearer(ADMIN_KEY)).json()
    assert report["reserved_usd"] == 0.0
