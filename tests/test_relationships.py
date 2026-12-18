"""Phase 5 — relationship checks."""

import unittest
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest
from core.relationships import numeric_pairs, grouped, cross_counts

DATA = Path(__file__).parent / "fixtures"


def launch(file):
    app = AppTest.from_string(f"""
import pandas as pd
from core.univariate import render_univariate
df = pd.read_csv({str((DATA/file).resolve())!r})
render_univariate(df, df.iloc[:12].copy())
""").run(timeout=20)
    app.toggle[0].set_value(True).run()
    return app


class RelationshipTests(unittest.TestCase):
    def setUp(self):
        self.df = pd.read_csv(DATA / "retail.csv")

    def test_correlations(self):
        _, matrix, pairs = numeric_pairs(
            self.df, ["Units", "Sales", "Cost", "DeliveryDays"]
        )
        self.assertEqual(len(pairs), 3)
        self.assertAlmostEqual(matrix.at["Sales", "Cost"], 0.978015, places=5)
        self.assertEqual(pairs[0]["Pairs"], 240)

    def test_undefined(self):
        data = pd.DataFrame(
            {"A": [1, 2, 3, 4], "B": [1, 2, None, float("inf")], "C": [3] * 4}
        )
        _, matrix, pairs = numeric_pairs(data, list(data))
        self.assertTrue(pd.isna(matrix.at["A", "B"]))
        self.assertTrue(pd.isna(matrix.at["A", "C"]))
        self.assertFalse(pairs)

    def test_negative(self):
        data = pd.DataFrame({"A": range(12), "B": range(12, 0, -1)})
        self.assertEqual(numeric_pairs(data, list(data))[2][0]["Pearson r"], -1)

    def test_means(self):
        _, table = grouped(self.df, "City", "Sales")
        self.assertEqual(table.at["Chennai", "mean"], 1062)
        self.assertEqual(table.at["Salem", "count"], 60)

    def test_counts(self):
        counts = cross_counts(self.df, "City", "Category")
        self.assertEqual(counts.shape, (4, 3))
        self.assertTrue((counts == 20).all().all())

    def test_ui(self):
        app = launch("retail.csv")
        self.assertFalse(app.exception)
        self.assertEqual(len(app.get("plotly_chart")), 2)
        app.selectbox[-1].select("City").run()
        self.assertFalse(app.exception)
        app.radio[0].set_value("Original").run()
        self.assertTrue(any("240 usable pairs" in c.value for c in app.caption))
        for mode in ["Category vs numeric", "Category vs category"]:
            app.selectbox[0].select(mode).run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.get("plotly_chart")), 1)

    def test_one_numeric(self):
        app = launch("sales.csv")
        self.assertFalse(app.exception)
        self.assertNotIn("Numeric vs numeric", app.selectbox[0].options)
