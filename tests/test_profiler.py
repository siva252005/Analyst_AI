import json
import unittest
from pathlib import Path

import pandas as pd
from core.profiler import build_profile

FIXTURES = Path(__file__).parent / "fixtures"


def sample(name):
    return build_profile(pd.read_csv(FIXTURES / name))


class ProfileTests(unittest.TestCase):
    def test_score(self):
        result = sample("sales.csv")["summary"]
        self.assertEqual(result["missing_cells"], 9)
        self.assertEqual(result["duplicate_rows"], 1)
        self.assertEqual(result["quality_score"], 80.5)

    def test_columns(self):
        cols = {c["Column"]: c for c in sample("sales.csv")["columns"]}
        self.assertEqual(cols["City"]["Missing %"], 12.5)
        self.assertEqual(cols["City"]["Distinct"], 2)
        self.assertTrue(cols["Channel"]["Constant"])
        self.assertEqual(cols["Notes"]["Type"], "Empty")
        self.assertFalse(cols["Notes"]["Constant"])

    def test_statistics(self):
        s = sample("sales.csv")["numeric"][0]
        self.assertEqual((s["Mean"], s["Median"]), (93.75, 40))
        self.assertEqual((s["Lower fence"], s["Upper fence"], s["Outliers"]), (-10, 90, 1))

    def test_text_only(self):
        self.assertEqual(sample("text.csv")["numeric"], [])

    def test_too_small(self):
        self.assertIsNone(sample("small.csv")["numeric"][0]["Outliers"])

    def test_zero_iqr(self):
        self.assertEqual(sample("flat.csv")["numeric"][0]["Outliers"], 1)

    def test_no_changes(self):
        df = pd.read_csv(FIXTURES / "sales.csv")
        original = df.copy(deep=True)
        build_profile(df)
        pd.testing.assert_frame_equal(df, original)

    def test_empty(self):
        with self.assertRaises(ValueError):
            build_profile(pd.DataFrame())

    def test_special_types(self):
        df = pd.DataFrame({"Flag": [True, False], "Date": pd.date_range("2026-01-01", periods=2),
                           "Amount": [1, float("inf")]})
        report = build_profile(df)
        self.assertEqual([c["Type"] for c in report["columns"]], ["Boolean", "Datetime", "Numeric"])
        self.assertEqual(report["numeric"][0]["Infinite"], 1)
        json.dumps(report, allow_nan=False)
