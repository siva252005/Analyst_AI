import json
from pathlib import Path
import unittest
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from core.business import calculate_kpis, suggest_columns
from core.query_planner import execute, mentioned, propose, validate, ModelError


FILE = Path(__file__).parent / "fixtures" / "retail.csv"


def plan(action, group="", metric="Total sales"):
    return {"action": action, "metric": metric, "group_by": group}


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.read_csv(FILE)
        self.roles = suggest_columns(self.data)
        self.metrics, _ = calculate_kpis(self.data, self.roles)

    def answer(self, request, pair=()):
        return execute(self.data, self.roles, self.metrics, request, pair)

    def test_overall(self):
        self.assertEqual(self.answer(plan("overall"))[0].iat[0, 0], 236400)

    def test_highest(self):
        result, _, sql = self.answer(plan("highest", "City"))
        self.assertEqual(result.iloc[0].tolist(), ["Chennai", 63720])
        self.assertIn("GROUP BY", sql)

    def test_lowest(self):
        result, _, _ = self.answer(plan("lowest", "City"))
        self.assertEqual(result.iloc[0].tolist(), ["Madurai", 55770])

    def test_ties(self):
        self.assertEqual(len(self.answer(plan("highest", "City", "Orders"))[0]), 4)

    def test_breakdown(self):
        result = self.answer(plan("breakdown", "Category"))[0]
        self.assertEqual(result["Total sales"].tolist(), [92160, 82800, 61440])

    def test_comparison(self):
        pair = mentioned(["Office", "Home"], "Compare Home and Office sales")
        self.assertEqual(self.answer(plan("compare", "Category"), pair)[1], 9360)

    def test_bad_plan(self):
        for item in [plan("unsupported"), plan("overall", "City"),
                     plan("highest", "Region"), plan("overall", metric="Customers"),
                     dict(plan("overall"), sql="SELECT 1")]:
            with self.assertRaises(ValueError):
                validate(item, ["Total sales"], ["City"])

    @patch("core.query_planner._request")
    def test_schema(self, request):
        expected = plan("highest", "City")
        request.return_value = {"done": True, "message": {
            "role": "assistant", "content": json.dumps(expected)}}
        actual = propose("Which city has highest sales?", ["Total sales"], ["City"])
        self.assertEqual(actual, expected)
        payload = request.call_args.args[1]
        self.assertFalse(payload["format"]["additionalProperties"])
        self.assertNotIn("Chennai", json.dumps(payload))

    @patch("core.query_planner._request")
    def test_bad_reply(self, request):
        request.return_value = {"done": True, "message": {
            "role": "assistant", "content": "invalid"}}
        with self.assertRaises(ModelError):
            propose("Total sales?", ["Total sales"], [])

    @patch("core.query_planner._request")
    def test_review(self, request):
        request.return_value = {"done": True, "message": {
            "role": "assistant", "content": json.dumps(plan("highest", "City"))}}
        app = AppTest.from_string(f"""
import pandas as pd
from core.business import render_business
render_business(pd.read_csv({str(FILE)!r}), "Original")
""").run(timeout=20)
        request.assert_not_called()
        app.text_input[0].input("Which city has the highest sales?").run()
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.dataframe), 0)
        app.button[1].click().run()
        self.assertEqual(app.dataframe[0].value.iat[0, 0], "Chennai")
        app.text_input[0].input("Total sales?").run()
        self.assertEqual(len(app.button), 1)
        request.assert_called_once()
