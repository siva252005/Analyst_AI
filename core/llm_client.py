"""Phase 7 — optional local model connection. No dataset is sent."""

import json
from http.client import HTTPConnection, HTTPException


MODEL = "qwen2.5:1.5b"
PROMPT = "Reply with exactly these two words and no punctuation: AnalystAI ready"


class ModelError(Exception):
    """A recoverable local model error."""


def _request(path, payload=None):
    connection = HTTPConnection("127.0.0.1", 11434, timeout=120 if payload else 5)
    try:
        if payload is None:
            connection.request("GET", path)
        else:
            connection.request(
                "POST", path, json.dumps(payload).encode("utf-8"),
                {"Content-Type": "application/json"},
            )

        response = connection.getresponse()
        if response.status != 200:
            raise ModelError(f"Ollama returned HTTP {response.status}. Check ollama list.")

        result = json.loads(response.read(1_000_000))
        if not isinstance(result, dict) or "error" in result:
            raise ModelError("Unexpected Ollama response. Check the local service.")
        return result

    except TimeoutError as error:
        raise ModelError("Ollama timed out. Close other apps and retry.") from error
    except (OSError, HTTPException) as error:
        raise ModelError("Open Ollama on this computer, then retry.") from error
    except (ValueError, RecursionError) as error:
        raise ModelError("Ollama returned invalid JSON. Restart Ollama.") from error
    finally:
        connection.close()


def check_model():
    models = _request("/api/tags").get("models")
    if not isinstance(models, list):
        raise ModelError("Ollama did not return a model list.")

    available = any(
        isinstance(item, dict) and MODEL in (item.get("name"), item.get("model"))
        for item in models
    )
    if not available:
        raise ModelError(f"Model missing. Run ollama pull {MODEL} and retry.")

    result = _request("/api/chat", {
        "model": MODEL,
        "messages": [{"role": "user", "content": PROMPT}],
        "stream": False,
        "options": {"temperature": 0, "num_predict": 24},
    })
    message = result.get("message")
    if result.get("done") is not True or not isinstance(message, dict):
        raise ModelError("Model generation did not finish. Retry the test.")

    text = message.get("content")
    if message.get("role") != "assistant" or not isinstance(text, str) or not text.strip():
        raise ModelError("No assistant reply received. Restart Ollama and retry.")

    return text.strip()


def render_llm_check():
    import streamlit as st

    st.subheader("Local AI connection")
    st.caption(f"Ollama · {MODEL}")
    st.caption("This test sends a fixed prompt only. No uploaded data is included.")

    if st.button("Test AI connection", key="analystai_test_ollama"):
        with st.spinner("Checking the local model..."):
            try:
                reply = check_model()
                exact = reply.casefold() == "analystai ready"
                st.session_state.llm_check = (True, reply, exact)
            except ModelError as error:
                st.session_state.llm_check = (False, str(error), False)

    last = st.session_state.get("llm_check")
    if last is None:
        return

    connected, detail, exact = last
    if not connected:
        st.warning(detail)
        st.caption("The existing analytics tools remain available.")
        return

    st.success("Last test passed. Local model responded.")
    st.text(detail)
    if not exact:
        st.caption("The reply differed from the requested wording.")
