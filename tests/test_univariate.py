import unittest
from pathlib import Path
import pandas as pd
from streamlit.testing.v1 import AppTest

from core.cleaner import clean_copy
from core.univariate import frequency_table, numeric_summary

SALES = Path(__file__).parent / "fixtures" / "sales.csv"


class UnivariateTests(unittest.TestCase):
    def test_sales(self):
        df = pd.read_csv(SALES)
        original = df.copy()
        values, stats = numeric_summary(df.Sales)
        self.assertEqual(stats["Mean"], 93.75)
        self.assertEqual(stats["Median"], 40)
        self.assertEqual(len(values), 8)
        self.assertGreater(stats["Skewness"], 0)
        self.assertGreater(stats["Excess kurtosis"], 0)
        pd.testing.assert_frame_equal(df, original)

    def test_city(self):
        table = frequency_table(pd.read_csv(SALES).City)
        self.assertEqual(table["Count"].tolist(), [4, 3])
        self.assertEqual(table["Share (%)"].tolist(), [57.14, 42.86])

    def test_small_and_constant(self):
        for values in [[1, 2], [5, 5, 5, 5]]:
            _, stats = numeric_summary(pd.Series(values))
            self.assertIsNone(stats["Skewness"])
            self.assertIsNone(stats["Excess kurtosis"])

    def test_missing_and_infinite(self):
        values, stats = numeric_summary(pd.Series([None, float("inf"), 12]))
        self.assertEqual(values.tolist(), [12])
        self.assertEqual(stats["Infinite values excluded"], 1)

    def test_cleaned_data(self):
        cleaned, _ = clean_copy(
            pd.read_csv(SALES),
            True,
            ["Notes"],
            [("City", False, "Keep", "Custom", "Unknown", "Keep")],
        )
        _, stats = numeric_summary(cleaned.Sales)
        self.assertAlmostEqual(stats["Mean"], 710 / 7)
        self.assertEqual(
            frequency_table(cleaned.City)["Count"].tolist(), [3, 3, 1]
        )

    def test_interactive_charts(self):
        app = AppTest.from_string(f"""
import pandas as pd
from core.univariate import render_univariate
from core.cleaner import clean_copy
df = pd.read_csv({str(SALES.resolve())!r})
cleaned, _ = clean_copy(df, True, ['Notes'], [('City', False, 'Keep', 'Custom', 'Unknown', 'Keep')])
render_univariate(df, cleaned)
""").run(timeout=20)
        self.assertFalse(app.exception)
        self.assertEqual(app.radio[0].value, "Approved copy")
        self.assertEqual(len(app.get("plotly_chart")), 2)
        app.radio[0].set_value("Original").run()
        app.selectbox[0].select("City").run()
        self.assertEqual(len(app.get("plotly_chart")), 1)
        self.assertEqual(app.metric[1].value, "1")
        app.selectbox[0].select("Notes").run()
        self.assertFalse(app.exception)
        self.assertFalse(app.get("plotly_chart"))
        self.assertTrue(app.info)
