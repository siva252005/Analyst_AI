import unittest
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from core.business import calculate_kpis, suggest_columns


DATA = Path(__file__).parent / "fixtures"


class BusinessTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.read_csv(DATA / "order_lines.csv")
        self.mapping = suggest_columns(self.data.columns)

    def test_repeated_orders(self):
        original = self.data.copy()
        result, warnings = calculate_kpis(self.data, self.mapping)
        self.assertFalse(warnings)
        self.assertEqual(result["Orders"], 3)
        self.assertEqual(result["Customers"], 2)
        self.assertEqual(result["Average order value"], 150)
        self.assertEqual(result["Total units"], 8)
        self.assertAlmostEqual(result["Margin (%)"], 100 / 3)
        pd.testing.assert_frame_equal(self.data, original)

    def test_retail(self):
        data = pd.read_csv(DATA / "retail.csv")
        metrics, issues = calculate_kpis(data, suggest_columns(data.columns))
        self.assertFalse(issues)
        self.assertEqual(metrics["Orders"], 240)
        self.assertEqual(metrics["Total sales"], 236400)
        self.assertEqual(metrics["Total cost"], 159351)
        self.assertEqual(metrics["Sales less cost"], 77049)
        self.assertEqual(metrics["Average order value"], 985)
        self.assertNotIn("Customers", metrics)

    def test_ambiguous(self):
        roles = suggest_columns(["Sales", "Revenue", "Unit Price", "Unit Cost"])
        self.assertIsNone(roles["Sales"])
        self.assertIsNone(roles["Cost"])

    def test_missing_id(self):
        self.data.loc[1, "Order ID"] = " "
        metrics, issues = calculate_kpis(self.data, self.mapping)
        self.assertTrue(issues)
        self.assertNotIn("Average order value", metrics)
        self.assertEqual(metrics["Total sales"], 450)

    def test_invalid_amount(self):
        for value in [None, float("inf"), "invalid"]:
            self.data["Revenue"] = [value, 50, 200, 100]
            metrics, issues = calculate_kpis(self.data, self.mapping)
            self.assertTrue(issues)
            self.assertNotIn("Total sales", metrics)
            self.assertNotIn("Margin (%)", metrics)
            self.assertEqual(metrics["Total cost"], 300)

    def test_zero_sales(self):
        self.data["Revenue"] = 0
        metrics, issues = calculate_kpis(self.data, self.mapping)
        self.assertTrue(issues)
        self.assertNotIn("Margin (%)", metrics)
        self.assertEqual(metrics["Sales less cost"], -300)

    def test_duplicate_mapping(self):
        self.mapping["Cost"] = "Revenue"
        with self.assertRaises(ValueError):
            calculate_kpis(self.data, self.mapping)

    def test_source_switch(self):
        app = AppTest.from_string("""
import pandas as pd
from core.univariate import render_univariate
data = pd.DataFrame({"Order":["A","B","B"], "Sales":[20,40,40]})
render_univariate(data, data.drop_duplicates())
""").run(timeout=30)
        self.assertFalse(app.exception)
        self.assertIn("60.00", [m.value for m in app.metric if m.label == "Total sales"])
        app.radio[0].set_value("Original").run(timeout=30)
        self.assertFalse(app.exception)
        self.assertIn("100.00", [m.value for m in app.metric if m.label == "Total sales"])
