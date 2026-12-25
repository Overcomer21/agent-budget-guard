"""python -m budget_guard --prices prices.json --budget 5.00 usage.jsonl

Reads one model call per line and prints one line per run: ALLOW, WARNING (at least 80% of the budget spent) or STOP.
Exit code: 0 = no run must stop (warnings included), 1 = at least one run must stop, 2 = the input cannot be used.
"""
from __future__ import annotations

import argparse
import json
import sys

from .guard import STOP, BudgetGuard
from .prices import PriceTable, UnknownModel


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="budget_guard", description="Check what AI agent runs cost against a budget.")
    ap.add_argument("usage", help="JSON Lines file: run_id, model, input_tokens, output_tokens")
    ap.add_argument("--prices", required=True, help="JSON file with US dollars per one million tokens")
    ap.add_argument("--budget", required=True, help="budget of one run in US dollars")
    a = ap.parse_args(argv)
    line_no = 0
    try:
        guard = BudgetGuard(PriceTable.load(a.prices), a.budget)
        with open(a.usage, encoding="utf-8") as f:
            for line_no, line in enumerate(f, 1):
                if line.strip():
                    c = json.loads(line)
                    guard.record(c["run_id"], c["model"], c["input_tokens"], c["output_tokens"])
    except (OSError, ArithmeticError, ValueError, KeyError, TypeError) as e:
        text = str(e) if isinstance(e, UnknownModel) else f"{type(e).__name__}: {e}"
        print(f"error{f' in line {line_no}' if line_no else ''}: {text}", file=sys.stderr)
        return 2
    decisions = [guard.check(r) for r in guard.runs()]
    for d in decisions:
        print(f"{d.status.upper():<7} {d.run_id}  spent ${d.spent:.4f} of ${d.budget:.2f}")
    return 1 if any(d.status == STOP for d in decisions) else 0


if __name__ == "__main__":
    sys.exit(main())
