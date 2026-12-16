"""Lightweight Telegram bot (Hermes worker) backed by the lagrantic gateway.

Designed for low-RAM VPS hosts (2.5 GB RAM): uses httpx with IPv4 forced (avoiding RackNerd IPv6
stalls) and long-polling getUpdates. Strictly restricted to TELEGRAM_ALLOWED_USERS.
"""
from __future__ import annotations

import asyncio
import logging
import os
import platform
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from middle_agentic.config import load_dotenv, magent_home

logger = logging.getLogger("middle_agentic.telegram")

SERVICE_NAME = "magent-telegram"
TELEGRAM_API = "https://api.telegram.org"


class TelegramBotError(RuntimeError):
    pass


@dataclass
class TelegramConfig:
    bot_token: str
    allowed_users: frozenset[int]
    gateway_url: str = "http://127.0.0.1:8000"
    gateway_api_key: str = ""
    model: str = "auto"
    session_prefix: str = "telegram"
    poll_timeout: int = 25


def env_file_path() -> Path:
    return magent_home() / "telegram.env"


def parse_allowed_users(raw: str) -> frozenset[int]:
    ids: set[int] = set()
    for part in raw.split(","):
        item = part.strip()
        if not item:
            continue
        try:
            ids.add(int(item))
        except ValueError as exc:
            raise TelegramBotError(f"invalid Telegram user id '{item}'; must be integer") from exc
    return frozenset(ids)


def load_telegram_config() -> TelegramConfig:
    load_dotenv(env_file_path())
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise TelegramBotError("TELEGRAM_BOT_TOKEN is not set (run `lagrant telegram setup`)")
    raw_users = os.getenv("TELEGRAM_ALLOWED_USERS", "").strip()
    allowed = parse_allowed_users(raw_users)
    if not allowed:
        raise TelegramBotError("TELEGRAM_ALLOWED_USERS is empty; refusing to start an open bot")
    return TelegramConfig(
        bot_token=token,
        allowed_users=allowed,
        gateway_url=os.getenv("TELEGRAM_GATEWAY_URL", "http://127.0.0.1:8000").rstrip("/"),
        gateway_api_key=os.getenv("TELEGRAM_GATEWAY_KEY", "").strip(),
        model=os.getenv("TELEGRAM_MODEL", "auto").strip() or "auto",
        session_prefix=os.getenv("TELEGRAM_SESSION_PREFIX", "telegram").strip() or "telegram",
    )


def save_telegram_env(
    *,
    bot_token: str,
    allowed_users: str,
    gateway_url: str = "http://127.0.0.1:8000",
    gateway_api_key: str = "",
    model: str = "auto",
) -> Path:
    parse_allowed_users(allowed_users)
    path = env_file_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"TELEGRAM_BOT_TOKEN={bot_token.strip()}",
        f"TELEGRAM_ALLOWED_USERS={allowed_users.strip()}",
        f"TELEGRAM_GATEWAY_URL={gateway_url.strip().rstrip('/')}",
        f"TELEGRAM_GATEWAY_KEY={gateway_api_key.strip()}",
        f"TELEGRAM_MODEL={model.strip() or 'auto'}",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    path.chmod(0o600)
    return path


def _ipv4_client(timeout: float = 35.0) -> httpx.AsyncClient:
    # Force IPv4 (local_address="0.0.0.0") so RackNerd IPv6 routing never stalls Telegram API calls.
    transport = httpx.AsyncHTTPTransport(local_address="0.0.0.0")
    return httpx.AsyncClient(transport=transport, timeout=timeout)


async def send_message(client: httpx.AsyncClient, token: str, chat_id: int, text: str) -> None:
    chunks = [text[i : i + 4000] for i in range(0, max(1, len(text)), 4000)]
    for chunk in chunks:
        resp = await client.post(
            f"{TELEGRAM_API}/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": chunk},
        )
        if resp.status_code >= 400:
            logger.warning("sendMessage failed (%s): %s", resp.status_code, resp.text[:200])


async def handle_update(
    update: dict[str, Any],
    *,
    cfg: TelegramConfig,
    tg_client: httpx.AsyncClient,
    gw_client: httpx.AsyncClient,
    session_epochs: dict[int, int],
) -> None:
    msg = update.get("message") or update.get("edited_message")
    if not isinstance(msg, dict):
        return
    chat = msg.get("chat") or {}
    user = msg.get("from") or {}
    chat_id = chat.get("id")
    user_id = user.get("id")
    text = (msg.get("text") or "").strip()
    if not isinstance(chat_id, int) or not text:
        return
    if user_id not in cfg.allowed_users and chat_id not in cfg.allowed_users:
        logger.warning("unauthorized Telegram message from user=%s chat=%s", user_id, chat_id)
        return

    if text.startswith("/start") or text.startswith("/help"):
        await send_message(
            tg_client,
            cfg.bot_token,
            chat_id,
            "lagrantic Hermes bot ready.\nCommands:\n"
            "/status - Gateway health\n"
            "/pending - List jobs waiting for input\n"
            "/approve <run_id> - Approve a waiting job\n"
            "/reply <run_id> <text> - Reply and resume a waiting job\n"
            "/reject <run_id> [reason] - Cancel a waiting job\n"
            "/reset - Start a new memory session\n"
            "Send any message to chat.",
        )
        return

    if text.startswith("/pending"):
        auth_headers = {"Authorization": f"Bearer {cfg.gateway_api_key}"} if cfg.gateway_api_key else {}
        try:
            resp = await gw_client.get(
                f"{cfg.gateway_url}/admin/jobs/runs",
                params={"status": "waiting_input", "limit": 20},
                headers=auth_headers,
            )
            if resp.status_code >= 400:
                reply = f"Gateway HTTP {resp.status_code}: {resp.text[:300]}"
            else:
                items = resp.json().get("data") or []
                if not items:
                    reply = "No jobs waiting for input."
                else:
                    lines = ["Pending approvals:"]
                    for r in items:
                        lines.append(f"- {r['id']} · {r['job_name']}: {(r.get('wait_prompt') or '')[:140]}")
                    lines.append("\nUse /approve <run_id>, /reply <run_id> <text>, or /reject <run_id>")
                    reply = "\n".join(lines)
        except Exception as exc:  # noqa: BLE001
            reply = f"Gateway error: {exc}"
        await send_message(tg_client, cfg.bot_token, chat_id, reply)
        return

    if text.startswith("/approve") or text.startswith("/reply") or text.startswith("/reject"):
        parts = text.split(None, 2)
        cmd = parts[0].split("@", 1)[0]
        if len(parts) < 2:
            await send_message(tg_client, cfg.bot_token, chat_id, f"Usage: {cmd} <run_id> [text]")
            return
        run_id = parts[1].strip()
        extra = parts[2].strip() if len(parts) > 2 else ""
        if cmd == "/reply" and not extra:
            await send_message(tg_client, cfg.bot_token, chat_id, "Usage: /reply <run_id> <text>")
            return
        approve = cmd != "/reject"
        auth_headers = {"Authorization": f"Bearer {cfg.gateway_api_key}"} if cfg.gateway_api_key else {}
        try:
            resp = await gw_client.post(
                f"{cfg.gateway_url}/admin/jobs/runs/{run_id}/resume",
                json={"approve": approve, "reply": extra, "actor": "telegram"},
                headers=auth_headers,
            )
            if resp.status_code >= 400:
                reply = f"Gateway HTTP {resp.status_code}: {resp.text[:300]}"
            else:
                data = resp.json()
                status = data.get("status", "?")
                out = (data.get("output") or data.get("error") or "").strip()[:1200]
                reply = f"[{data.get('job_name', '?')}] {status}\n\n{out}".strip()
        except Exception as exc:  # noqa: BLE001
            reply = f"Gateway error: {exc}"
        await send_message(tg_client, cfg.bot_token, chat_id, reply)
        return

    if text.startswith("/reset"):
        session_epochs[chat_id] = session_epochs.get(chat_id, 0) + 1
        await send_message(tg_client, cfg.bot_token, chat_id, "New memory session started.")
        return

    if text.startswith("/status"):
        try:
            resp = await gw_client.get(f"{cfg.gateway_url}/health")
            data = resp.json()
            tiers = ", ".join(f"{t['name']}:{'ok' if t.get('available') else 'off'}" for t in data.get("chain", []))
            mem = data.get("memory", {})
            reply = f"Gateway: {data.get('node', {}).get('name', '?')} ({data.get('status')})\nTiers: {tiers}\nMemory: {mem.get('nodes', 0)} nodes"
        except Exception as exc:  # noqa: BLE001
            reply = f"Gateway error: {exc}"
        await send_message(tg_client, cfg.bot_token, chat_id, reply)
        return

    epoch = session_epochs.get(chat_id, 0)
    session_id = f"{cfg.session_prefix}-{chat_id}" if epoch == 0 else f"{cfg.session_prefix}-{chat_id}-{epoch}"
    headers = {"X-Session-Id": session_id, "X-Job": "telegram-hermes"}
    if cfg.gateway_api_key:
        headers["Authorization"] = f"Bearer {cfg.gateway_api_key}"

    try:
        resp = await gw_client.post(
            f"{cfg.gateway_url}/v1/chat/completions",
            json={"model": cfg.model, "messages": [{"role": "user", "content": text}], "stream": False},
            headers=headers,
        )
        if resp.status_code >= 400:
            reply = f"Gateway HTTP {resp.status_code}: {resp.text[:300]}"
        else:
            payload = resp.json()
            reply = ((payload.get("choices") or [{}])[0].get("message") or {}).get("content") or "(empty response)"
    except Exception as exc:  # noqa: BLE001
        reply = f"Gateway unreachable: {exc}"

    await send_message(tg_client, cfg.bot_token, chat_id, reply)


async def run_bot(cfg: TelegramConfig) -> None:
    offset = 0
    session_epochs: dict[int, int] = {}
    logger.info("starting Telegram polling bot (gateway=%s, allowed=%s)", cfg.gateway_url, sorted(cfg.allowed_users))
    async with _ipv4_client(timeout=cfg.poll_timeout + 10.0) as tg_client, httpx.AsyncClient(timeout=120.0) as gw_client:
        while True:
            try:
                resp = await tg_client.get(
                    f"{TELEGRAM_API}/bot{cfg.bot_token}/getUpdates",
                    params={"offset": offset, "timeout": cfg.poll_timeout},
                )
                data = resp.json()
                if not data.get("ok"):
                    logger.warning("getUpdates error: %s", data)
                    await asyncio.sleep(3)
                    continue
                for update in data.get("result", []):
                    offset = max(offset, int(update["update_id"]) + 1)
                    await handle_update(
                        update,
                        cfg=cfg,
                        tg_client=tg_client,
                        gw_client=gw_client,
                        session_epochs=session_epochs,
                    )
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001
                logger.warning("polling error: %s", exc)
                await asyncio.sleep(3)


def install_service() -> str:
    if platform.system() != "Linux":
        raise TelegramBotError("systemd user service install is supported on Linux; use `lagrant telegram run` on macOS")
    unit_dir = Path.home() / ".config" / "systemd" / "user"
    unit_dir.mkdir(parents=True, exist_ok=True)
    unit = (
        "[Unit]\n"
        "Description=lagrantic Telegram Hermes bot\n"
        "After=magent-gateway.service\n\n"
        "[Service]\n"
        f"ExecStart={sys.executable} -m middle_agentic telegram run\n"
        "Restart=on-failure\n"
        "RestartSec=5\n\n"
        "[Install]\n"
        "WantedBy=default.target\n"
    )
    unit_path = unit_dir / f"{SERVICE_NAME}.service"
    unit_path.write_text(unit, encoding="utf-8")
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
    subprocess.run(["systemctl", "--user", "enable", "--now", f"{SERVICE_NAME}.service"], check=True)
    return f"systemd user unit installed: {unit_path}"


def uninstall_service() -> str:
    if platform.system() != "Linux":
        raise TelegramBotError("systemd user service uninstall is supported on Linux")
    unit_path = Path.home() / ".config" / "systemd" / "user" / f"{SERVICE_NAME}.service"
    subprocess.run(["systemctl", "--user", "disable", "--now", f"{SERVICE_NAME}.service"], check=False)
    unit_path.unlink(missing_ok=True)
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=False)
    return f"systemd user unit removed ({SERVICE_NAME}.service)"
