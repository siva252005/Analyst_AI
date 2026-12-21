import json
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from core.llm_client import MODEL, PROMPT, ModelError, check_model


class LocalModelTests(unittest.TestCase):
    def setUp(self):
        patcher = patch("core.llm_client.HTTPConnection")
        self.addCleanup(patcher.stop)
        self.client = patcher.start()
        self.connection = self.client.return_value
        self.response = self.connection.getresponse.return_value
        self.response.status = 200
        self.tags = {"models": [{"name": MODEL}]}

    def responses(self, *items):
        self.response.read.side_effect = [json.dumps(item).encode() for item in items]

    def test_fixed_prompt(self):
        self.responses(self.tags, {
            "done": True, "message": {"role": "assistant", "content": "AnalystAI ready"}
        })
        self.assertEqual(check_model(), "AnalystAI ready")
        calls = self.connection.request.call_args_list
        self.assertEqual(calls[0].args, ("GET", "/api/tags"))
        self.assertEqual(calls[1].args[:2], ("POST", "/api/chat"))
        payload = json.loads(calls[1].args[2])
        self.assertEqual(payload["messages"], [{"role": "user", "content": PROMPT}])
        self.assertEqual(payload["model"], MODEL)
        self.assertFalse(payload["stream"])
        for call in self.client.call_args_list:
            self.assertEqual(call.args, ("127.0.0.1", 11434))

    def test_missing_model(self):
        self.responses({"models": []})
        with self.assertRaisesRegex(ModelError, "ollama pull"):
            check_model()
        self.assertEqual(self.connection.request.call_count, 1)

    def test_service_offline(self):
        self.connection.request.side_effect = ConnectionRefusedError()
        with self.assertRaisesRegex(ModelError, "Open Ollama"):
            check_model()
        self.connection.close.assert_called_once()

    def test_timeout(self):
        self.connection.getresponse.side_effect = TimeoutError()
        with self.assertRaisesRegex(ModelError, "timed out"):
            check_model()

    def test_bad_json(self):
        self.response.read.return_value = b"wrong"
        with self.assertRaisesRegex(ModelError, "invalid JSON"):
            check_model()

    def test_http_error(self):
        self.response.status = 503
        with self.assertRaisesRegex(ModelError, "503"):
            check_model()

    def test_incomplete_or_blank(self):
        for reply in [{"done": False}, {"done": True, "message": {"role": "assistant", "content": ""}}]:
            self.responses(self.tags, reply)
            with self.assertRaises(ModelError):
                check_model()

    def test_sidebar(self):
        self.responses(self.tags, {
            "done": True, "message": {"role": "assistant", "content": "Ready!"}
        })
        app = AppTest.from_string("""
import streamlit as st
from core.llm_client import render_llm_check
with st.sidebar:
    render_llm_check()
st.title("Analytics")
""").run(timeout=20)
        self.client.assert_not_called()
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.success)
        self.connection.request.side_effect = ConnectionRefusedError()
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.success)
        self.assertTrue(app.warning)
        self.assertEqual(app.title[0].value, "Analytics")
