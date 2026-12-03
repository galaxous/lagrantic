"""Daily budget decisions and in-flight cost reservations, made before any model is called.

The effective limit for a request is the configured daily cap, lowered (never raised) by the client's
X-Budget-USD header. A header of 0 means no paid spending for that request.

Only free and local tiers are considered zero-cost. A tier with an unknown label ("custom") is treated
as paid when the budget is exhausted, so an unpriced model cannot keep spending past the cap.

Before a paid request starts, its estimated cost is reserved in memory so concurrent requests cannot
slip past the daily cap together. The reservation is released as soon as the request finishes and its
actual cost is written to the usage ledger.
"""
from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

import litellm

from middle_agentic.providers.registry import ResolvedTier

Status = Literal["ok", "downgraded", "blocked"]
ZERO_COST_LABELS = frozenset({"free", "local"})
DEFAULT_ESTIMATED_OUTPUT_TOKENS = 512


@dataclass(frozen=True)
class BudgetDecision:
    tiers: list[ResolvedTier]
    status: Status
    budget_usd: float | None
    spent_usd: float
    estimated_usd: float = 0.0


class BudgetReservations:
    """In-memory tracker of estimated USD currently reserved by in-flight requests."""

    def __init__(self) -> None:
        self._active: dict[str, tuple[str, float]] = {}

    def reserved(self, key: str | None = None) -> float:
        if key is None:
            return sum(amount for _, amount in self._active.values())
        return sum(amount for owner, amount in self._active.values() if owner == key)

    def reserve(self, key: str, amount_usd: float) -> str:
        if amount_usd <= 0:
            return ""
        token = uuid.uuid4().hex
        self._active[token] = (key, amount_usd)
        return token

    def release(self, token: str) -> None:
        if token:
            self._active.pop(token, None)


def effective_budget(daily_usd: float, header_usd: float | None) -> float | None:
    """None means no limit. daily_usd == 0 disables the configured cap."""
    limit = daily_usd if daily_usd > 0 else None
    if header_usd is not None:
        limit = header_usd if limit is None else min(limit, header_usd)
    return limit


def _is_zero_cost(tier: ResolvedTier) -> bool:
    if tier.price_in or tier.price_out:
        return False
    return tier.tier in ZERO_COST_LABELS


def _rough_prompt_tokens(messages: Sequence[dict[str, Any]]) -> int:
    chars = 0
    for message in messages:
        content = message.get("content")
        if isinstance(content, str):
            chars += len(content)
        elif isinstance(content, list):
            chars += sum(len(str(part.get("text", ""))) for part in content if isinstance(part, dict))
        elif content is not None:
            chars += len(str(content))
    return max(1, chars // 4)


def estimate_tier_cost(
    tier: ResolvedTier,
    messages: Sequence[dict[str, Any]],
    params: dict[str, Any] | None = None,
) -> float:
    """Conservative pre-call USD estimate for a single tier. Returns 0.0 when free, local, or unpriced."""
    if _is_zero_cost(tier):
        return 0.0
    prompt_tokens = _rough_prompt_tokens(messages)
    raw_out = (params or {}).get("max_completion_tokens") or (params or {}).get("max_tokens")
    output_tokens = raw_out if isinstance(raw_out, int) and not isinstance(raw_out, bool) and raw_out > 0 else DEFAULT_ESTIMATED_OUTPUT_TOKENS
    if tier.price_in is not None and tier.price_out is not None:
        return (prompt_tokens * tier.price_in + output_tokens * tier.price_out) / 1_000_000
    try:
        prompt_cost, completion_cost = litellm.cost_per_token(
            model=tier.litellm_model,
            prompt_tokens=prompt_tokens,
            completion_tokens=output_tokens,
        )
        return max(0.0, float(prompt_cost) + float(completion_cost))
    except Exception:  # noqa: BLE001 - unpriced model
        return 0.0


def decide(
    candidates: list[ResolvedTier],
    *,
    spent_usd: float,
    budget_usd: float | None,
    on_exceed: str,
    reserved_usd: float = 0.0,
    messages: Sequence[dict[str, Any]] | None = None,
    params: dict[str, Any] | None = None,
) -> BudgetDecision:
    effective_spent = spent_usd + reserved_usd
    if budget_usd is None:
        return BudgetDecision(candidates, "ok", budget_usd, effective_spent, estimated_usd=0.0)
    if effective_spent >= budget_usd:
        if on_exceed == "block":
            return BudgetDecision([], "blocked", budget_usd, effective_spent, estimated_usd=0.0)
        free = [tier for tier in candidates if _is_zero_cost(tier)]
        if free:
            return BudgetDecision(free, "downgraded", budget_usd, effective_spent, estimated_usd=0.0)
        return BudgetDecision([], "blocked", budget_usd, effective_spent, estimated_usd=0.0)

    if messages is None:
        return BudgetDecision(candidates, "ok", budget_usd, effective_spent, estimated_usd=0.0)

    remaining = budget_usd - effective_spent
    kept: list[ResolvedTier] = []
    max_estimated = 0.0
    dropped_paid = False
    has_fitting_paid = False
    for tier in candidates:
        if _is_zero_cost(tier):
            kept.append(tier)
            continue
        estimated = estimate_tier_cost(tier, messages, params)
        if estimated <= remaining:
            kept.append(tier)
            has_fitting_paid = True
            if estimated > max_estimated:
                max_estimated = estimated
        else:
            dropped_paid = True

    if not dropped_paid:
        return BudgetDecision(kept, "ok", budget_usd, effective_spent, estimated_usd=max_estimated)
    if on_exceed == "block" and not has_fitting_paid:
        return BudgetDecision([], "blocked", budget_usd, effective_spent, estimated_usd=0.0)
    if kept:
        return BudgetDecision(kept, "downgraded", budget_usd, effective_spent, estimated_usd=max_estimated)
    return BudgetDecision([], "blocked", budget_usd, effective_spent, estimated_usd=0.0)
