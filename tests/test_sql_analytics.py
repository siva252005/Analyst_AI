import unittest
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from core.business import calculate_kpis, suggest_columns
from core.sql_analytics import run_summary


DATA = Path(__file__).parent / "fixtures"


def summarize(data, group=None):
    roles = suggest_columns(data.columns)
    metrics, _ = calculate_kpis(data, roles)
    return run_summary(data, roles, metrics, group)


class SQLTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.read_csv(DATA / "sql_orders.csv")

    def test_overall(self):
        row = summarize(self.data)[0].iloc[0]
        self.assertEqual(row.orders, 4)
        self.assertEqual(row.customers, 3)
        self.assertEqual(row.total_sales, 450)
        self.assertEqual(row.total_cost, 310)
        self.assertEqual(row.total_units, 9)
        self.assertEqual(row.average_order_value, 112.5)
        self.assertAlmostEqual(row.margin_pct, 140 / 450 * 100)

    def test_groups(self):
        original = self.data.copy()
        result, _ = summarize(self.data, "City")
        self.assertEqual(result.total_sales.tolist(), [250, 200, 0])
        self.assertEqual(result.orders.tolist(), [2, 1, 1])
        self.assertTrue(pd.isna(result.group_label.iloc[-1]))
        self.assertTrue(pd.isna(result.margin_pct.iloc[-1]))
        pd.testing.assert_frame_equal(self.data, original)

    def test_retail(self):
        data = pd.read_csv(DATA / "retail.csv")
        result, _ = summarize(data, "Category")
        self.assertEqual(result.group_label.tolist(), ["Home", "Office", "Books"])
        self.assertEqual(result.total_sales.tolist(), [92160, 82800, 61440])
        self.assertEqual(result.total_sales.sum(), 236400)

    def test_skipped_measure(self):
        self.data["Sales"] = float("nan")
        result, _ = summarize(self.data)
        self.assertNotIn("total_sales", result)
        self.assertNotIn("margin_pct", result)
        self.assertEqual(result.total_cost.iloc[0], 310)

    def test_headers(self):
        column = 'Region "A" / North'
        result, sql = summarize(self.data.rename(columns={"City": column}), column)
        self.assertNotIn(column, sql)
        self.assertEqual(len(result), 3)

    def test_trim_ids(self):
        self.data.loc[0, "Order ID"] = " A "
        self.assertEqual(summarize(self.data)[0].orders.iloc[0], 4)

    def test_approved_copy(self):
        app = AppTest.from_string("""
import pandas as pd
from core.univariate import render_univariate
df = pd.DataFrame({"City":["A","B","B"], "Sales":[10,20,20]})
render_univariate(df, df.drop_duplicates())
""").run(timeout=30)
        next(x for x in app.toggle if x.label == "Run SQL analytics").set_value(True).run(timeout=30)
        self.assertFalse(app.exception)

        def totals():
            return next(x.value.total_sales.tolist() for x in app.dataframe
                        if "total_sales" in x.value.columns)

        self.assertEqual(totals(), [30])
        app.radio[0].set_value("Original").run(timeout=30)
        self.assertEqual(totals(), [50])
        next(x for x in app.selectbox if x.label == "Group SQL results by").select("City").run(timeout=30)
        self.assertEqual(totals(), [40, 10])
