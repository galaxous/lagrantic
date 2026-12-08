"""Unit tests for the Hermes Telegram bot (auth allowlist, commands, and gateway forwarding)."""
from __future__ import annotations

from typing import Any

import httpx
import pytest

from middle_agentic.telegram_bot import TelegramBotError, TelegramConfig, handle_update, parse_allowed_users


def test_parse_allowed_users_validates_integers() -> None:
    assert parse_allowed_users("123, 456 ") == frozenset({123, 456})
    with pytest.raises(TelegramBotError):
        parse_allowed_users("123,abc")


@pytest.mark.asyncio
async def test_unauthorized_user_is_ignored() -> None:
    sent: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append({"url": str(request.url)})
        return httpx.Response(200, json={"ok": True})

    transport = httpx.MockTransport(handler)
    cfg = TelegramConfig(bot_token="tok", allowed_users=frozenset({111}))
    async with httpx.AsyncClient(transport=transport) as tg, httpx.AsyncClient(transport=transport) as gw:
        await handle_update(
            {"update_id": 1, "message": {"chat": {"id": 999}, "from": {"id": 999}, "text": "hello"}},
            cfg=cfg,
            tg_client=tg,
            gw_client=gw,
            session_epochs={},
        )
    assert sent == []


@pytest.mark.asyncio
async def test_authorized_user_forwards_to_gateway_and_replies() -> None:
    tg_sent: list[str] = []
    gw_headers: dict[str, str] = {}

    def tg_handler(request: httpx.Request) -> httpx.Response:
        import json
        tg_sent.append(json.loads(request.content)["text"])
        return httpx.Response(200, json={"ok": True})

    def gw_handler(request: httpx.Request) -> httpx.Response:
        gw_headers.update(dict(request.headers))
        return httpx.Response(200, json={"choices": [{"message": {"content": "pong from gateway"}}]})

    cfg = TelegramConfig(bot_token="tok", allowed_users=frozenset({111}), gateway_api_key="mag_test")
    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(tg_handler)) as tg,
        httpx.AsyncClient(transport=httpx.MockTransport(gw_handler)) as gw,
    ):
        await handle_update(
            {"update_id": 1, "message": {"chat": {"id": 111}, "from": {"id": 111}, "text": "ping"}},
            cfg=cfg,
            tg_client=tg,
            gw_client=gw,
            session_epochs={},
        )
    assert tg_sent == ["pong from gateway"]
    assert gw_headers["x-session-id"] == "telegram-111"
    assert gw_headers["x-job"] == "telegram-hermes"
    assert gw_headers["authorization"] == "Bearer mag_test"
