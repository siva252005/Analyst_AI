import json
import unittest
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from core.eda_report import build_eda, html_report

DATA = Path(__file__).parent / "fixtures"


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.read_csv(DATA / "retail.csv")
        self.report = build_eda(
            self.data, "Original", category="City", measure="Sales"
        )

    def test_top_city(self):
        top = self.report["group_means"][0]
        self.assertEqual(
            (top["Group"], top["Mean"], top["Rows"]), ("Chennai", 1062, 60)
        )

    def test_correlations(self):
        self.assertEqual(len(self.report["relationships"]), 3)
        self.assertEqual(self.report["relationships"][0]["Pearson r"], 0.978)

    def test_ties(self):
        cols = {row["Column"]: row for row in self.report["leaders"]}
        self.assertEqual(cols["City"]["Tied values"], 4)
        self.assertEqual(cols["Channel"]["Count each"], 131)
        self.assertIn("Order", self.report["high_cardinality_skipped"])

    def test_sales(self):
        profile = build_eda(pd.read_csv(DATA / "sales.csv"), "Original")
        self.assertEqual(profile["numeric"][0]["Shape"], "Right-skewed")
        self.assertEqual(profile["numeric"][0]["Mean"], 93.75)
        self.assertEqual(profile["missing_cells"], 9)

    def test_missing(self):
        data = pd.DataFrame({"a": [1, float("inf"), None], "b": [5, 5, 5]})
        result = build_eda(data, "Original")
        self.assertIsNone(result["numeric"][1]["Skewness"])
        self.assertEqual(result["numeric"][0]["Excluded"], 2)
        json.dumps(result, allow_nan=False)

    def test_html(self):
        data = pd.DataFrame({"x": ["<script>"]})
        page = html_report(build_eda(data, "Original"))
        self.assertIn(b"&lt;script&gt;", page)
        self.assertNotIn(b"<script>", page)

    def test_source(self):
        meta = {
            "file_name": "sales.xlsx",
            "sheet_name": "Sales",
            "file_hash": "abc",
        }
        for mode, expected in [("Original", None), ("Approved copy", "time")]:
            report = build_eda(self.data, mode, meta, "time")
            self.assertEqual(report["approval_utc"], expected)
            self.assertEqual(report["original_sha256"], "abc")
            self.assertEqual(report["worksheet"], "Sales")

    def test_downloads(self):
        app = AppTest.from_string(f"""
import pandas as pd
from core.univariate import render_univariate
from core.cleaner import clean_copy
df=pd.read_csv({str((DATA/'sales.csv').resolve())!r})
cleaned,_=clean_copy(df, True,['Notes'],[('City',False,'Keep','Custom','Unknown','Keep')])
render_univariate(df,cleaned,{{"file_name":"sales.csv"}})
""").run(timeout=20)
        self.assertFalse(app.exception)
        self.assertEqual(len(app.get("download_button")), 2)
        self.assertTrue(
            any("7 rows · 0 missing cells" in c.value for c in app.caption)
        )
        app.radio[0].set_value("Original").run()
        self.assertTrue(
            any("8 rows · 9 missing cells" in c.value for c in app.caption)
        )
        app.toggle[0].set_value(True).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.get("download_button")), 2)
