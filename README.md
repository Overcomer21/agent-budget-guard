# Agent Budget Guard

AI coding agents can loop for hours and spend money while nobody is watching. Agent Budget Guard adds up the token cost
of every agent run and says when a run must stop.

```
python -m budget_guard --prices examples/prices.json --budget 5.00 examples/usage.jsonl
ALLOW   fix-login  spent $0.2900 of $5.00
STOP    overnight-loop  spent $11.2500 of $5.00
```

Each run gets one status:

- `ALLOW`: the run has spent less than 80% of its budget.
- `WARNING`: the run has spent at least 80% and less than 100% of its budget. It may continue, but it will stop soon.
- `STOP`: the run has spent its whole budget or more.

Exit code: `0` no run must stop (a warning alone keeps `0`), `1` at least one run must stop, `2` the input cannot be
used. A model without a price is an error, never zero cost.

In Python:

```python
from budget_guard import BudgetGuard, PriceTable

guard = BudgetGuard(PriceTable.load("examples/prices.json"), budget="5.00")
decision = guard.record("run-1", "large-model", input_tokens=900_000, output_tokens=200_000)
decision.status  # "allow", "warning" or "stop"
```

Python 3.10 or later, no other packages. The prices in `examples/` are samples, not a real price list.

## How changes are made

A Jira ticket starts the NEXUS SDLC. Agents plan, write, review and test the change; a person approves the plan and the
result. The change then arrives here as a pull request, TeamCity builds it, and a person merges it.

## Test

`python -m unittest discover -s tests -v`, or `ci/build.ps1` for the full build on Windows.
