import json
from pathlib import Path
import unittest
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from core.agent import record, run_agent, TOOLS
from core.business import calculate_kpis, suggest_columns
from core.llm_client import ModelError


FILE = Path(__file__).parent / "fixtures" / "agent_orders.csv"


def plan(action, group="City"):
    return {"metric": "Total sales", "action": action, "group_by": group}


def reply(item):
    return {"done": True, "message": {"role": "assistant", "content": json.dumps(item)}}


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.read_csv(FILE)
        self.mapping = suggest_columns(self.data)
        self.metrics, _ = calculate_kpis(self.data, self.mapping)
        self.history = []
        mock = patch("core.explanations._request")
        self.model = mock.start()
        self.addCleanup(mock.stop)
        self.model.return_value = reply({"opening": "0", "detail": "method"})

    def ask(self, request, pair=()):
        return run_agent(self.data, self.mapping, self.metrics, "Question",
                         request, pair, self.history)

    def test_registry(self):
        self.assertEqual(set(TOOLS), {"overall", "compare", "highest", "lowest", "breakdown"})

    def test_python(self):
        answer, text = self.ask(plan("overall", ""))
        self.assertEqual(answer[0].iat[0, 0], 700)
        self.assertIsNone(answer[2])
        self.assertIn("700.00", text[1])
        self.assertIn("Python KPI", self.history[-1]["steps"])

    def test_ranking(self):
        answer, _ = self.ask(plan("highest"))
        self.assertEqual(answer[0].iloc[0].tolist(), ["Chennai", 300])
        self.assertIn("GROUP BY", answer[2])

    def test_all_ties(self):
        answer, text = self.ask(plan("lowest"))
        self.assertEqual(set(answer[0]["Group"]), {"Salem", "Madurai"})
        self.assertIn("tied", text[1])

    def test_comparison(self):
        answer, _ = self.ask(plan("compare", "Category"), ("Home", "Books"))
        self.assertEqual(answer[1], 300)
        self.assertEqual(self.history[-1]["groups"], ["Home", "Books"])

    def test_invalid_plan(self):
        with self.assertRaises(ValueError):
            self.ask(plan("unregistered"))
        self.model.assert_not_called()
        self.assertEqual(self.history[-1]["status"], "Failed")

    def test_offline(self):
        self.model.side_effect = ModelError("offline")
        answer, summary = self.ask(plan("highest"))
        self.assertEqual(summary[0], "Fallback summary")
        self.assertIn("Chennai", summary[1])

    def test_history_limit(self):
        for i in range(24):
            record(self.history, str(i), "Failed", [])
        self.assertEqual(len(self.history), 20)
        self.assertEqual(self.history[0]["question"], "4")

    @patch("core.query_planner._request")
    def test_flow(self, planner):
        planner.return_value = reply(plan("highest"))
        self.model.side_effect = [ModelError("offline"), reply({"opening":"0", "detail":"scope"})]
        app = AppTest.from_string(f"""
import pandas as pd
import streamlit as st
from core.business import render_business
source = st.radio("Test source", ["Original", "Approved copy"])
render_business(pd.read_csv({str(FILE)!r}), source)
""").run(timeout=25)

        def click(label):
            next(b for b in app.button if b.label == label).click().run(timeout=20)
            self.assertFalse(app.exception)

        next(t for t in app.toggle if t.label == "Agent mode").set_value(True).run()
        app.text_input[0].input("Which city has highest sales?").run()
        click("Generate plan")
        self.model.assert_not_called()
        self.assertFalse(app.dataframe)
        click("Approve and run agent")
        self.assertEqual(app.dataframe[0].value.iat[0, 1], 300)
        with patch("core.query_planner.execute") as execute:
            click("Retry explanation")
            execute.assert_not_called()
        self.assertEqual(len(app.session_state["agent_history"]), 2)
        self.assertTrue(any("AI-assisted" in c.value for c in app.caption))
        click("Clear agent history")
        self.assertFalse(app.session_state["agent_history"])
        self.model.side_effect = None
        click("Approve and run agent")
        self.assertEqual(len(app.session_state["agent_history"]), 1)
        app.radio[0].set_value("Approved copy").run()
        self.assertFalse(app.dataframe)
        self.assertFalse(app.session_state["agent_history"])
        planner.assert_called_once()
