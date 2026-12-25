import contextlib
import io
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from budget_guard import BudgetGuard, PriceTable, UnknownModel
from budget_guard.__main__ import main

PRICES = {"small": {"input": "0.50", "output": "1.50"}, "large": {"input": "3", "output": "15"}}


class PriceTests(unittest.TestCase):
    def test_cost_is_exact(self):
        self.assertEqual(PriceTable(PRICES).cost("large", 100_000, 20_000), Decimal("0.6"))

    def test_unknown_model_is_an_error(self):
        with self.assertRaises(UnknownModel):
            PriceTable(PRICES).cost("other", 1, 1)

    def test_bad_prices_and_counts_are_refused(self):
        for bad in ({"m": {"input": "1"}}, {"m": {"input": "-1", "output": "1"}}, {"m": {"input": "NaN", "output": "1"}}):
            with self.assertRaises(ValueError):
                PriceTable(bad)
        for n in (-1, 1.5, True, "7"):
            with self.assertRaises(ValueError):
                PriceTable(PRICES).cost("small", n, 0)


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.guard = BudgetGuard(PriceTable(PRICES), "1.00")

    def test_run_continues_below_the_budget(self):
        d = self.guard.record("r1", "large", 100_000, 20_000)
        self.assertEqual((d.status, d.spent), ("allow", Decimal("0.6")))

    def test_run_stops_exactly_at_the_budget(self):
        self.assertEqual(self.guard.record("r1", "small", 2_000_000, 0).status, "stop")

    def test_run_warns_exactly_at_80_percent(self):
        d = self.guard.record("r1", "small", 1_600_000, 0)
        self.assertEqual((d.status, d.spent), ("warning", Decimal("0.8")))

    def test_run_is_allowed_just_below_80_percent(self):
        d = self.guard.record("r1", "small", 1_599_999, 0)
        self.assertEqual((d.status, d.spent), ("allow", Decimal("0.7999995")))

    def test_run_warns_just_below_the_budget(self):
        d = self.guard.record("r1", "small", 1_999_999, 0)
        self.assertEqual((d.status, d.spent), ("warning", Decimal("0.9999995")))

    def test_run_stops_above_the_budget(self):
        self.assertEqual(self.guard.record("r1", "small", 3_000_000, 0).status, "stop")

    def test_runs_are_counted_separately(self):
        self.guard.record("r1", "small", 2_000_000, 0)
        self.assertEqual(self.guard.check("r2").status, "allow")

    def test_failed_call_does_not_change_the_total(self):
        self.guard.record("r1", "small", 1_000, 0)
        with self.assertRaises(UnknownModel):
            self.guard.record("r1", "other", 1_000, 0)
        self.assertEqual(self.guard.check("r1").spent, Decimal("0.0005"))

    def test_budget_must_be_more_than_zero(self):
        for b in (0, -1, "NaN"):
            with self.assertRaises(ValueError):
                BudgetGuard(PriceTable(PRICES), b)


class CommandTests(unittest.TestCase):
    def run_cli(self, calls, budget="1.00"):
        with tempfile.TemporaryDirectory() as d:
            p, u = Path(d, "prices.json"), Path(d, "usage.jsonl")
            p.write_text(json.dumps(PRICES), encoding="utf-8")
            u.write_text("\n".join(json.dumps(c) if isinstance(c, dict) else c for c in calls), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = main(["--prices", str(p), "--budget", budget, str(u)])
            return code, out.getvalue(), err.getvalue()

    def call(self, run, tokens, model="small"):
        return {"run_id": run, "model": model, "input_tokens": tokens, "output_tokens": 0}

    def test_within_budget_gives_exit_code_0(self):
        code, out, _ = self.run_cli([self.call("a", 1_000_000)])
        self.assertEqual(code, 0)
        self.assertIn("ALLOW   a  spent $0.5000 of $1.00", out)

    def test_over_budget_gives_exit_code_1(self):
        code, out, _ = self.run_cli([self.call("a", 1_000), self.call("b", 3_000_000)])
        self.assertEqual(code, 1)
        self.assertIn("STOP    b", out)

    def test_warning_alone_gives_exit_code_0(self):
        code, out, _ = self.run_cli([self.call("a", 1_000_000), self.call("b", 1_600_000)])
        self.assertEqual(code, 0)
        self.assertIn("ALLOW   a  spent $0.5000 of $1.00", out)
        self.assertIn("WARNING b  spent $0.8000 of $1.00", out)
        self.assertEqual(len(out.splitlines()), 2)

    def test_warning_and_stop_give_exit_code_1(self):
        code, out, _ = self.run_cli([self.call("a", 1_999_999), self.call("b", 2_000_000)])
        self.assertEqual(code, 1)
        self.assertIn("WARNING a", out)
        self.assertIn("STOP    b", out)

    def test_bad_input_gives_exit_code_2_with_the_line(self):
        code, _, err = self.run_cli([self.call("a", 1), "not json"])
        self.assertEqual(code, 2)
        self.assertIn("line 2", err)
        self.assertEqual(self.run_cli([self.call("a", 1, "other")])[0], 2)
        self.assertEqual(self.run_cli([self.call("a", 1)], budget="abc")[0], 2)


if __name__ == "__main__":
    unittest.main()
