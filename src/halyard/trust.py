"""Cost provenance for session reports and accounting summaries."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from halyard.ai_log import AiSession


COST_BASIS_LABELS = {
    "captured": "Tool-reported",
    "calculated": "Pricing-table estimate",
    "manual": "Manually entered",
    "unknown": "Unknown provenance",
    "local": "Local inference",
    "missing": "Cost unavailable",
    "allocated": "Plan allocation",
    "unallocated": "Plan cost unallocated",
}


def session_trust(s: AiSession) -> str:
    """Return the dollar basis before any report-time plan allocation."""
    from halyard.collectors import model_is_local

    if s.cost_basis in ("captured", "calculated", "manual"):
        return s.cost_basis
    if s.cost_usd:
        return "unknown"
    if s.cost_basis == "local" or s.billing == "local" or model_is_local(s.model):
        return "local"
    return "missing"


def aggregate_trust(labels: Iterable[str]) -> str:
    """Reduce a list of trust labels to a single aggregate label."""
    unique = set(labels)
    if not unique:
        return "missing"
    if len(unique) == 1:
        return next(iter(unique))
    return "mixed"


@dataclass(frozen=True)
class CostAmount:
    sessions: int
    usd: float


def summarize_costs(items: Iterable[tuple[str, CostAmount]]) -> dict[str, CostAmount]:
    amounts: dict[str, Decimal] = defaultdict(Decimal)
    counts: dict[str, int] = defaultdict(int)
    for basis, amount in items:
        amounts[basis] += Decimal(str(amount.usd))
        counts[basis] += amount.sessions
    return {
        basis: CostAmount(counts[basis], float(amount.quantize(Decimal("0.0001"), ROUND_HALF_UP)))
        for basis, amount in sorted(amounts.items())
    }


def session_cost_breakdown(sessions: Iterable[AiSession]) -> dict[str, CostAmount]:
    return summarize_costs((session_trust(s), CostAmount(1, s.cost_usd)) for s in sessions)
