"""Token prices per model, in US dollars per one million tokens. Decimal is used so that money is never rounded by accident."""
from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation

MILLION = Decimal(1_000_000)


class UnknownModel(KeyError):
    """The model has no price. A run with an unknown price cannot be controlled, so this is an error, not zero."""

    def __str__(self):
        return f"no price for model {self.args[0]!r}"


class PriceTable:
    def __init__(self, prices: dict):
        self._prices = {}
        for model, p in prices.items():
            try:
                pair = Decimal(str(p["input"])), Decimal(str(p["output"]))
            except (KeyError, TypeError, InvalidOperation) as e:
                raise ValueError(f"model {model!r} needs a numeric input and output price") from e
            if not all(x.is_finite() and x >= 0 for x in pair):
                raise ValueError(f"model {model!r} has an invalid price")
            self._prices[model] = pair

    @classmethod
    def load(cls, path) -> "PriceTable":
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f))

    def cost(self, model: str, input_tokens: int, output_tokens: int) -> Decimal:
        for n in (input_tokens, output_tokens):
            if isinstance(n, bool) or not isinstance(n, int) or n < 0:
                raise ValueError("token counts must be whole numbers, zero or more")
        if model not in self._prices:
            raise UnknownModel(model)
        price_in, price_out = self._prices[model]
        return (price_in * input_tokens + price_out * output_tokens) / MILLION
