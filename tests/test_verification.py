import json
from pathlib import Path
import unittest
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from core.agent import run_agent
from core.business import calculate_kpis, suggest_columns
from core.query_planner import execute
from core.verification import verify, VerificationBlocked


FILE = Path(__file__).parent / "fixtures" / "verification.csv"


def request(action, metric="Total sales", group="City"):
    return {"action": action, "metric": metric, "group_by": "" if action == "overall" else group}


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.df = pd.read_csv(FILE)
        self.roles = suggest_columns(self.df)
        self.kpis, _ = calculate_kpis(self.df, self.roles)

    def answer(self, plan, pair=()):
        return execute(self.df, self.roles, self.kpis, plan, pair)

    def check(self, plan, pair=(), answer=None):
        report = verify(self.df, self.roles, self.kpis, plan, pair,
                        answer if answer is not None else self.answer(plan, pair))
        json.dumps(report, allow_nan=False)
        return report

    def test_all_metrics(self):
        self.assertEqual(len(self.kpis), 8)
        for metric in self.kpis:
            with self.subTest(metric=metric):
                report = self.check(request("overall", metric))
                self.assertEqual(report["status"], "Verified")
        self.assertEqual(self.kpis["Average order value"], 112.5)

    def test_grouped_metrics(self):
        for metric in self.kpis:
            with self.subTest(metric=metric):
                self.assertEqual(self.check(request("breakdown", metric))["status"], "Verified")

    def test_tied_leaders(self):
        result = self.check(request("highest"))
        self.assertEqual(set(result["expected_groups"]), {"Salem", "Chennai"})

    def test_lost_tie(self):
        plan = request("highest")
        result, _, sql = self.answer(plan)
        self.assertEqual(self.check(plan, answer=(result.head(1), None, sql))["status"], "Mismatch")

    def test_wrong_answer(self):
        plan = request("overall")
        result, _, _ = self.answer(plan)
        result.iloc[0, 0] += 1
        self.assertEqual(self.check(plan, answer=(result, None, None))["status"], "Mismatch")

    def test_reversed_pair(self):
        plan = request("compare", group="Category")
        pair = ("Home", "Books")
        result, gap, sql = self.answer(plan, pair)
        self.assertEqual(self.check(plan, pair)["difference"]["python"], 190)
        self.assertEqual(self.check(plan, pair, (result.iloc[::-1], gap, sql))["status"], "Mismatch")

    def test_wrong_difference(self):
        plan = request("compare")
        pair = ("Salem", "Madurai")
        result, _, sql = self.answer(plan, pair)
        self.assertEqual(self.check(plan, pair, (result, 500, sql))["status"], "Mismatch")

    def test_missing_label(self):
        self.df.loc[0, "City"] = None
        report = self.check(request("breakdown"))
        self.assertEqual(report["status"], "Verified")
        self.assertIn(None, report["expected_groups"])

    def test_undefined_margin(self):
        report = self.check(request("breakdown", "Margin (%)"))
        row = next(r for r in report["checks"] if r["group"] == "Coimbatore")
        self.assertFalse(row["defined"])
        self.assertIsNone(row["python"])

    def test_failed_engine(self):
        with patch("core.verification.run_summary", side_effect=ValueError("offline")):
            self.assertEqual(self.check(request("overall"))["status"], "Unverified")

    def test_mismatch_blocks_agent(self):
        history = []
        with patch("core.verification.run_summary", return_value=(
                pd.DataFrame({"total_sales": [999]}), "test")), patch("core.agent.summarize") as model:
            with self.assertRaises(VerificationBlocked):
                run_agent(self.df, self.roles, self.kpis, "Sales?", request("overall"), (), history)
            model.assert_not_called()
        self.assertEqual(history[-1]["status"], "Mismatch")

    @patch("core.query_planner.propose", return_value=request("overall"))
    def test_manual_block_and_recover(self, planner):
        app = AppTest.from_string(f"""
import pandas as pd
from core.business import render_business
render_business(pd.read_csv({str(FILE)!r}), "Original")
""").run(timeout=20)
        app.text_input[0].input("Total sales?").run(timeout=20)
        app.button[0].click().run(timeout=20)
        with patch("core.verification.run_summary", side_effect=ValueError("offline")):
            app.button[1].click().run(timeout=20)
        self.assertFalse(app.exception)
        self.assertTrue(app.error)
        self.assertFalse(app.dataframe)
        self.assertFalse(any(b.label == "Explain result" for b in app.button))
        app.button[1].click().run(timeout=20)
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["verification"]["status"], "Verified")
        self.assertEqual(app.dataframe[0].value.iat[0, 0], 450)
        app.text_input[0].input("Orders?").run()
        self.assertFalse(app.success)
