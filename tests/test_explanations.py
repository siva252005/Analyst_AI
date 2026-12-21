import json
import unittest
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from core.explanations import evidence, choose_wording, ModelError


def make_plan(action, metric="Total sales"):
    return {"metric": metric, "action": action,
            "group_by": "" if action == "overall" else "City"}


def reply(obj):
    return {"done": True, "message": {"role": "assistant", "content": json.dumps(obj)}}


class ExplanationTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame({"Group": ["Home", "Office"], "Total sales": [92160, 82800]})

    def test_overall(self):
        leads, _ = evidence(pd.DataFrame({"Total sales": [236400]}), make_plan("overall"))
        self.assertTrue(all("236,400.00" in s for s in leads))

    def test_ties(self):
        leads, _ = evidence(self.data.assign(Orders=60), make_plan("highest", "Orders"))
        self.assertIn("tied", leads[0])
        self.assertIn("60 each", leads[0])

    def test_compare(self):
        _, details = evidence(self.data, make_plan("compare"))
        self.assertIn("9,360.00", details["gap"])
        self.assertIn("11.30%", details["relative"])

    def test_zero(self):
        self.data.loc[1, "Total sales"] = 0
        self.assertNotIn("relative", evidence(self.data, make_plan("compare"))[1])

    def test_margin(self):
        self.data["Margin (%)"] = [40, 50]
        _, details = evidence(self.data, make_plan("compare", "Margin (%)"))
        self.assertIn("10.00 percentage points lower", details["gap"])
        self.assertNotIn("relative", details)

    def test_breakdown(self):
        self.data["Total sales"] = [None, 10]
        self.assertIn("1 of 2", evidence(self.data, make_plan("breakdown"))[1]["coverage"])

    @patch("core.explanations._request")
    def test_model_selection(self, request):
        request.return_value = reply({"opening": "0", "detail": "gap"})
        plan = make_plan("compare")
        text = choose_wording("Compare", plan, *evidence(self.data, plan))
        self.assertIn("9,360.00", text)
        self.assertNotIn("Home", json.dumps(request.call_args.args[1]))

    @patch("core.explanations._request")
    def test_reject_invented_claim(self, request):
        request.return_value = reply({"opening": "Sales are 999999", "detail": "gap"})
        plan = make_plan("compare")
        with self.assertRaises(ModelError):
            choose_wording("Compare", plan, *evidence(self.data, plan))

    @patch("core.explanations._request")
    @patch("core.query_planner._request")
    def test_approval_fallback_and_reset(self, planner, model):
        planner.return_value = reply(make_plan("highest"))
        model.side_effect = [ModelError("offline"), reply({"opening":"0", "detail":"scope"})]
        app = AppTest.from_string("""
import pandas as pd
from core.business import render_business
df = pd.DataFrame({"City":["Chennai","Salem"], "Sales":[100, 70]})
render_business(df, "Original")
""").run(timeout=20)

        def click(label):
            next(b for b in app.button if b.label == label).click().run(timeout=20)
            self.assertFalse(app.exception)

        app.text_input[0].input("Which city has the highest sales?").run()
        click("Generate plan")
        click("Run approved plan")
        model.assert_not_called()
        click("Explain result")
        self.assertTrue(any("Fallback" in x.value for x in app.caption))
        self.assertTrue(any("Chennai" in x.value for x in app.text))
        click("Explain result")
        self.assertTrue(any("AI-assisted" in x.value for x in app.caption))
        planner.assert_called_once()
        app.text_input[0].input("What are total sales?").run()
        self.assertFalse(app.dataframe)
        self.assertFalse(app.text)
