import json
from pathlib import Path
import unittest
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from core.dashboard import make_chart, chart_html, chart_options, suggest_style
from core.llm_client import ModelError


FILE = Path(__file__).parent / "fixtures" / "dashboard.csv"


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame({"Group": ["North", "South"], "Total sales": [20, -10]})

    def fig(self, style="Bars"):
        return make_chart(self.df, "Total sales", "Region", style, "Original")

    def test_single_group(self):
        self.assertEqual(chart_options(self.df.head(1), "Total sales"), ["KPI"])

    def test_card(self):
        self.df = self.df.head(1)
        self.assertEqual(self.fig("KPI").data[0].value, 20)

    def test_signed_bars(self):
        trace = self.fig().data[0]
        self.assertEqual(trace.type, "bar")
        self.assertNotEqual(*trace.marker.color)

    def test_dots(self):
        self.assertEqual(self.fig("Dots").data[0].mode, "markers")

    def test_dates(self):
        self.df["Group"] = ["2026-03-02", "2026-01-01"]
        self.assertEqual(self.fig("Line").data[0].y[0], -10)

    def test_invalid_dates(self):
        self.df["Group"] = ["2026-02-30", "2026-01-01"]
        with self.assertRaises(ValueError):
            self.fig("Line")

    def test_all_missing(self):
        self.df["Total sales"] = None
        with self.assertRaises(ValueError):
            self.fig()

    def test_export(self):
        html = chart_html(self.fig())
        self.assertIn("Plotly.newPlot", html)
        self.assertNotIn('<script src="https://cdn.plot.ly', html)

    @patch("core.dashboard._request")
    def test_ai(self, call):
        call.return_value = {"done": True, "message": {"role":"assistant","content":'{"style":"Dots"}'}}
        self.assertEqual(suggest_style(["Bars","Dots"], "Total sales", 2), "Dots")
        self.assertNotIn("North", json.dumps(call.call_args.args[1]))

    @patch("core.dashboard._request")
    def test_disallowed_style(self, call):
        call.return_value = {"done":True,"message":{"role":"assistant","content":'{"style":"Line"}'}}
        with self.assertRaises(ModelError):
            suggest_style(["Bars","Dots"], "Total sales", 2)

    def app(self):
        return AppTest.from_string(f"""
import pandas as pd
from core.business import render_business
render_business(pd.read_csv({str(FILE)!r}), "Original")
""").run(timeout=20)

    def test_dashboard_filter_and_exports(self):
        app = self.app()
        next(t for t in app.toggle if t.label == "Open dashboard").set_value(True).run(timeout=20)
        def select(label, value):
            next(s for s in app.selectbox if s.label == label).select(value).run(timeout=20)
            self.assertFalse(app.exception)
        select("Group dashboard by", "City")
        self.assertEqual(app.dataframe[-1].value["Total sales"].tolist(), [500,350,150])
        select("Filter column","Category")
        app.multiselect[0].select("Home").run(timeout=20)
        self.assertFalse(app.exception)
        self.assertEqual(app.dataframe[-1].value["Total sales"].sum(), 720)
        next(c for c in app.checkbox if c.label == "Prepare offline HTML").check().run(timeout=20)
        self.assertEqual(len(app.get("download_button")), 2)
        self.assertFalse(app.exception)

    @patch("core.query_planner.propose", return_value={
        "action":"breakdown","metric":"Total sales","group_by":"City"})
    def test_verified_chart(self, planner):
        app = self.app()
        app.text_input[0].input("Sales by City").run(timeout=20)
        app.button[0].click().run(timeout=20)
        app.button[1].click().run(timeout=20)
        next(t for t in app.toggle if t.label == "Show verified chart").set_value(True).run(timeout=20)
        self.assertFalse(app.exception)
        self.assertTrue(app.get("plotly_chart"))
        app.text_input[0].input("Other question").run(timeout=20)
        self.assertFalse(app.get("plotly_chart"))

    @patch("core.verification.verify", return_value={"status":"Mismatch", "issues":["Test error"]})
    def test_mismatch_blocks_chart(self, check):
        app = self.app()
        next(t for t in app.toggle if t.label == "Open dashboard").set_value(True).run(timeout=20)
        self.assertFalse(app.exception)
        self.assertFalse(app.get("plotly_chart"))
        self.assertTrue(any("withheld" in w.value for w in app.warning))
