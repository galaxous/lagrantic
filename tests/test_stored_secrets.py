"""Stored-only secrets (Telegram bot token): kept in the OS store, never exported to shells or login env."""
from __future__ import annotations

import pytest

from middle_agentic import tokens
from middle_agentic.cli import build_parser


class DictStore:
    def __init__(self) -> None:
        self.values: dict[str, str] = {}

    def get(self, provider: str):
        return self.values.get(provider)

    def set(self, provider: str, value: str) -> None:
        self.values[provider] = value

    def delete(self, provider: str) -> bool:
        return self.values.pop(provider, None) is not None


def test_telegram_token_is_stored_and_read_back() -> None:
    store = DictStore()
    assert tokens.set_token(store, "telegram", "123:abc") == "stored telegram token"
    assert tokens.get_token(store, "telegram") == "123:abc"


def test_telegram_is_listed_but_never_exported() -> None:
    store = DictStore()
    store.set("telegram", "123:abc")
    listing = tokens.list_tokens(store)
    assert any(line.startswith("telegram: set") for line in listing)
    profile = tokens.managed_block("zsh", python_exe="/usr/bin/python3")
    assert "TELEGRAM_BOT_TOKEN" not in profile
    assert "telegram" not in tokens.PROVIDERS
    assert "TELEGRAM_BOT_TOKEN" not in tokens.ENV_TO_PROVIDER


def test_telegram_cannot_become_a_login_environment_variable() -> None:
    with pytest.raises(tokens.TokenError, match="stored only"):
        tokens.launch_agent_plist("telegram")


def test_unknown_secret_names_are_still_refused() -> None:
    with pytest.raises(tokens.TokenError):
        tokens.get_token(DictStore(), "nonsense")


def test_cli_accepts_telegram_as_a_token_name() -> None:
    args = build_parser().parse_args(["token", "get", "telegram"])
    assert args.provider == "telegram"
