"""Phase 8 — route approved requests to a fixed set of local tools."""

from datetime import datetime, timezone
import json
import math

import duckdb
import pandas as pd

from core import explanations
from core.verification import require_match
from core.llm_client import ModelError
from core.sql_analytics import run_summary


def overall(data, mapping, metrics, plan, pair, measures):
    metric = plan["metric"]
    return pd.DataFrame({metric: [metrics[metric]]}), None, None


def grouped(data, mapping, metrics, plan, pair, measures):
    action, metric = plan["action"], plan["metric"]
    table, sql = run_summary(data, mapping, metrics, plan["group_by"])
    result = table[["group_label", measures[metric]]].copy()
    result.columns = ["Group", metric]
    delta = None

    if action == "compare":
        if len(pair) != 2 or pair[0] == pair[1]:
            raise ValueError("Choose two different groups.")
        result = result.set_index("Group").reindex(list(pair)).reset_index()
        if result[metric].isna().any():
            raise ValueError("Both groups need a defined value.")
        delta = float(result.iloc[0, 1]) - float(result.iloc[1, 1])
        if not math.isfinite(delta):
            raise ValueError("The difference exceeds the supported range.")
    elif action in ("highest", "lowest"):
        valid = result.dropna()
        if valid.empty:
            raise ValueError("No named groups have a defined value.")
        target = valid[metric].max() if action == "highest" else valid[metric].min()
        result = valid[valid[metric] == target]
    else:
        result = result.sort_values(metric, ascending=False, kind="stable")

    return result, delta, sql


TOOLS = {
    "overall": ("Python KPI", overall),
    "highest": ("DuckDB maximum by group", grouped),
    "lowest": ("DuckDB minimum by group", grouped),
    "breakdown": ("DuckDB grouped summary", grouped),
    "compare": ("DuckDB group comparison", grouped),
}


def record(history, question, status, steps, plan=None, pair=()):
    history.append({
        "utc": datetime.now(timezone.utc).isoformat(),
        "question": question,
        "status": status,
        "steps": list(steps),
        "plan": dict(plan) if plan else None,
        "groups": list(pair),
    })
    del history[:-20]


def summarize(question, plan, result):
    leads, details = explanations.evidence(result, plan)
    try:
        text = explanations.choose_wording(question, plan, leads, details)
        return "AI-assisted explanation", text
    except ModelError:
        return "Fallback summary", leads[0] + " " + details.get("gap", details["method"])


def run_agent(data, mapping, metrics, question, plan, pair, history, audit=None):
    # Imported here to keep both UI modes on the same validation path.
    from core.query_planner import execute

    if audit is None:
        audit = {}
    steps = ["User approved the plan"]
    try:
        answer = execute(data, mapping, metrics, plan, pair)
        steps.extend(["Plan validated", TOOLS[plan["action"]][0], "Evidence prepared"])
        require_match(data, mapping, metrics, plan, pair, answer, audit)
        steps.append("Verified with Python and DuckDB")
        summary = summarize(question, plan, answer[0])
    except (ValueError, TypeError, OverflowError, duckdb.Error):
        record(history, question, audit.get("status", "Failed"), steps + ["Stopped before publishing"], plan, pair)
        raise

    steps.append(summary[0])
    record(history, question, summary[0], steps, plan, pair)
    return answer, summary


def show_history(history, context):
    import streamlit as st

    with st.expander("Agent history"):
        st.caption("Last 20 agent events for this table and mapping. Times are UTC.")
        if not history:
            st.caption("No events yet.")
            return
        for item in reversed(history):
            st.text(f"{item['utc'][:19]} UTC · {item['status']}")
            st.text(item["question"])
            st.text(" → ".join(item["steps"]))
            if item["groups"]:
                st.text("Compared: " + " / ".join(item["groups"]))
        st.caption("The JSON contains questions, selected group names and source details.")
        st.download_button(
            "Download agent history (JSON)",
            json.dumps({"context": context, "events": history}, indent=2, default=str),
            "agent_history.json", "application/json",
        )
        if st.button("Clear agent history"):
            history.clear()
            st.rerun()
