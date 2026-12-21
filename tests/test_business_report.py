import json
from pathlib import Path
import unittest

import pandas as pd
from streamlit.testing.v1 import AppTest

from core.business import calculate_kpis, suggest_columns
from core.business_report import build_report, compare_groups, html_report, rank_groups
from core.sql_analytics import run_summary


DATA = Path(__file__).parent / "fixtures" / "comparison.csv"


class ReportTests(unittest.TestCase):
    def setUp(self):
        df = pd.read_csv(DATA)
        mapping = suggest_columns(df.columns)
        self.metrics, _ = calculate_kpis(df, mapping)
        self.table, self.sql = run_summary(df, mapping, self.metrics, "Region")
        self.ranked = rank_groups(self.table, "total_sales")

    def report(self, source="Original"):
        return build_report(
            self.ranked, self.sql, [{"field": "Sales"}], "Region", source,
            {"file_name": "<script>x</script>", "file_hash": "abc"},
            self.metrics, measure="total_sales", approval="example",
        )

    def test_ties(self):
        self.assertEqual(self.ranked["rank"].tolist(), [1, 2, 2, 4])
        self.assertNotIn("rank", self.table)

    def test_difference(self):
        result = compare_groups(self.ranked, "total_sales", 0, 1)
        self.assertEqual(result["difference_a_minus_b"], 40)
        self.assertEqual(result["relative_difference_pct"], 25)
        reverse = compare_groups(self.ranked, "total_sales", 1, 0)
        self.assertEqual(reverse["relative_difference_pct"], -20)

    def test_zero_baseline(self):
        result = compare_groups(self.ranked, "total_sales", 0, 3)
        self.assertIsNone(result["relative_difference_pct"])

    def test_margin(self):
        ranked = rank_groups(self.table, "margin_pct")
        self.assertTrue(pd.isna(ranked["rank"].iloc[-1]))
        result = compare_groups(ranked, "margin_pct", 0, 1)
        self.assertEqual(result["unit"], "percentage points")
        self.assertEqual(result["difference_a_minus_b"], 10)
        self.assertIsNone(result["relative_difference_pct"])

    def test_same_group(self):
        with self.assertRaises(ValueError):
            compare_groups(self.ranked, "total_sales", 0, 0)

    def test_json(self):
        report = json.loads(json.dumps(self.report(), allow_nan=False))
        self.assertIsNone(report["rows"][-1]["margin_pct"])
        self.assertIsNone(report["approval_utc"])
        self.assertEqual(self.report("Approved copy")["approval_utc"], "example")
        self.assertEqual(report["original_sha256"], "abc")

    def test_html(self):
        html = html_report(self.report())
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertIn("North", html)

    def test_interface(self):
        app = AppTest.from_string(f"""
import pandas as pd
from core.business import render_business
render_business(pd.read_csv({str(DATA.resolve())!r}), "Original")
""").run(timeout=30)
        app.toggle[0].set_value(True).run(timeout=30)
        self.assertFalse(app.exception)
        self.assertEqual(len(app.get("download_button")), 2)
        next(s for s in app.selectbox if s.label == "Group SQL results by").select("Region").run()
        self.assertFalse(app.exception)
        self.assertIn("+40.00", [m.value for m in app.metric])
        self.assertEqual(len(app.get("download_button")), 2)
