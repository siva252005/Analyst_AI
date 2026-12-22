"""Phase 9 — cross-check approved answers on the same active table."""

from datetime import datetime, timezone
import json
import math

import duckdb
import pandas as pd

from core.sql_analytics import run_summary


COLUMNS = {
    "Total sales": "total_sales", "Total cost": "total_cost",
    "Total units": "total_units", "Orders": "orders", "Customers": "customers",
    "Average order value": "average_order_value",
    "Sales less cost": "sales_less_cost", "Margin (%)": "margin_pct",
}
COUNTS = {"Orders", "Customers"}
TOLERANCE = 0.000001


class VerificationBlocked(ValueError):
    pass


def _python_metric(frame, mapping, metric):
    def total(role):
        values = pd.to_numeric(frame[mapping[role]], errors="raise")
        if values.isna().any():
            raise ValueError("Missing numeric input.")
        return math.fsum(values)

    def distinct(role):
        ids = frame[mapping[role]]
        if ids.isna().any():
            raise ValueError("Missing ID.")
        keys = {str(x).strip() for x in ids}
        if "" in keys:
            raise ValueError("Blank ID.")
        return len(keys)

    if metric == "Orders":
        return distinct("Order ID")
    if metric == "Customers":
        return distinct("Customer ID")
    if metric == "Total cost":
        return total("Cost")
    if metric == "Total units":
        return total("Units")
    sales = total("Sales")
    if metric == "Total sales":
        return sales
    if metric == "Average order value":
        return sales / distinct("Order ID")
    difference = sales - total("Cost")
    if metric == "Sales less cost":
        return difference
    if metric == "Margin (%)":
        return 100 * (difference / sales) if sales > 0 else None
    raise ValueError("Unsupported metric.")


def _label(value):
    return None if pd.isna(value) else str(value)


def _value(value):
    if pd.isna(value):
        return None
    if not math.isfinite(value):
        raise ValueError("Non-finite result.")
    return float(value)


def _rows(frame, field, group):
    keys = [_label(x) for x in frame[group]] if group else [None]
    if len(frame) != len(keys) or len(keys) != len(set(keys)):
        raise ValueError("Unexpected number of rows or repeated labels.")
    return dict(zip(keys, map(_value, frame[field])))


def _same(a, b, metric):
    if a is None or b is None:
        return a is b
    return a == b if metric in COUNTS else abs(a - b) <= TOLERANCE


def _selection(values, action, pair):
    if action == "compare":
        if len(pair) != 2 or pair[0] == pair[1] or any(values.get(k) is None for k in pair):
            raise ValueError("Comparison groups unavailable.")
        return list(pair)
    if action in ("highest", "lowest"):
        valid = {k: v for k, v in values.items() if k is not None and v is not None}
        best = (max if action == "highest" else min)(valid.values())
        return [k for k, v in valid.items() if v == best]
    if action not in ("overall", "breakdown"):
        raise ValueError("Unsupported operation.")
    return list(values)


def verify(data, mapping, metrics, plan, pair, answer):
    report = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "status": "Unverified", "plan": dict(plan), "pair": list(pair),
        "rows": len(data), "checks": [], "issues": [],
        "absolute_tolerance": TOLERANCE,
        "scope": "Arithmetic for the approved plan and mapping. Counts and labels must match exactly.",
    }
    try:
        action, metric = plan["action"], plan["metric"]
        group = plan["group_by"] or None
        if metric not in metrics or (group is None) != (action == "overall"):
            raise ValueError("Invalid scope.")

        # Recompute from raw active columns, independently of the KPI cards.
        frames = [(None, data)] if group is None else data.groupby(
            data[group].astype("string"), dropna=False, sort=False
        )
        python = {_label(k): _value(_python_metric(f, mapping, metric)) for k, f in frames}
        sql_frame, report["sql"] = run_summary(data, mapping, metrics, group)
        sql = _rows(sql_frame, COLUMNS[metric], "group_label" if group else None)
        result, delta, _ = answer
        shown = _rows(result, metric, "Group" if group else None)
        issues = report["issues"]

        for key in dict.fromkeys([*python, *sql]):
            a, b = python.get(key), sql.get(key)
            match = key in python and key in sql and _same(a, b, metric)
            report["checks"].append({
                "group": key, "python": a, "duckdb": b, "match": match,
                "defined": a is not None and b is not None,
            })
            if not match:
                issues.append("Group or value mismatch between engines.")

        if not any(v is not None for v in python.values()):
            raise ValueError("No defined values to check.")

        expected = _selection(python, action, pair)
        report["expected_groups"] = expected
        report["returned"] = [{"group": k, "value": v} for k, v in shown.items()]
        if set(expected) != set(_selection(sql, action, pair)) or set(expected) != set(shown):
            issues.append("Returned groups or ties differ.")
        if any(k not in python or not _same(python[k], v, metric) for k, v in shown.items()):
            issues.append("Returned values differ from the recalculation.")

        if action == "compare":
            a, b = pair
            expected_gap = _value(python[a] - python[b])
            sql_gap = _value(sql[a] - sql[b])
            report["difference"] = {
                "python": expected_gap, "duckdb": sql_gap, "returned": _value(delta)
            }
            if list(shown) != list(pair) or not all(
                _same(expected_gap, x, metric) for x in (sql_gap, _value(delta))
            ):
                issues.append("Comparison order or difference mismatch.")
        elif delta is not None:
            issues.append("Unexpected comparison difference.")

        report["issues"] = list(dict.fromkeys(issues))
        report["status"] = "Mismatch" if issues else "Verified"
    except (ValueError, TypeError, ArithmeticError, LookupError, duckdb.Error) as error:
        report["issues"].append(f"Cross-check incomplete ({type(error).__name__}). Check inputs and groups.")
        if any(not check["match"] for check in report["checks"]):
            report["status"] = "Mismatch"
    return report


def require_match(data, mapping, metrics, plan, pair, answer, audit):
    audit.update(verify(data, mapping, metrics, plan, pair, answer))
    if audit["status"] != "Verified":
        raise VerificationBlocked("Result withheld. Review the verification evidence.")


def show_verification(audit):
    import streamlit as st

    status = audit["status"]
    if status == "Verified":
        st.success("Verified · Python and DuckDB agree on the approved calculation.")
    else:
        st.error(f"{status} · Result and explanation withheld.")
        for issue in audit["issues"]:
            st.warning(issue)

    st.caption("Check the question and column choices separately. Agreement covers arithmetic only.")
    with st.expander("Verification evidence"):
        checks = audit["checks"]
        st.caption(f"{len(checks)} checks. Null means undefined. Full details are in the JSON.")
        st.json(checks[:20])
        if audit["status"] != "Verified" and "returned" in audit:
            st.caption("Diagnostic values only. Publication was blocked.")
            st.json(audit["returned"][:20])
        if "difference" in audit:
            st.json(audit["difference"])
        st.caption("The report includes group labels, file details and column mappings.")
        st.download_button("Download verification (JSON)",
                           json.dumps(audit, indent=2, default=str, allow_nan=False),
                           "verification.json", "application/json")
