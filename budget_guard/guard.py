"""Decides after every model call whether an agent run may continue."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .prices import PriceTable

ALLOW = "allow"
STOP = "stop"


@dataclass(frozen=True)
class Decision:
    run_id: str
    status: str
    spent: Decimal
    budget: Decimal


class BudgetGuard:
    """Keeps the spending of each run. A run stops when it has spent its whole budget."""

    def __init__(self, prices: PriceTable, budget):
        self.prices = prices
        self.budget = Decimal(str(budget))
        if not self.budget.is_finite() or self.budget <= 0:
            raise ValueError("budget must be more than zero")
        self._spent: dict[str, Decimal] = {}

    def record(self, run_id: str, model: str, input_tokens: int, output_tokens: int) -> Decision:
        """Add one model call to a run and return the decision for the next call."""
        cost = self.prices.cost(model, input_tokens, output_tokens)
        self._spent[run_id] = self._spent.get(run_id, Decimal(0)) + cost
        return self.check(run_id)

    def check(self, run_id: str) -> Decision:
        spent = self._spent.get(run_id, Decimal(0))
        status = STOP if spent >= self.budget else ALLOW
        return Decision(run_id, status, spent, self.budget)

    def runs(self) -> list[str]:
        return sorted(self._spent)
