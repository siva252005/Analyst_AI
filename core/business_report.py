"""Phase 6 — compare groups and export the current SQL results."""

from html import escape
import json
import math

import pandas as pd


def rank_groups(table, measure):
    """Use competition ranks. Missing metrics stay unranked."""
    values = table[measure]
    if values.isin([math.inf, -math.inf]).any():
        raise ValueError("Choose a measure with finite values.")

    ranks = values.rank(method="min", ascending=False).astype("Int64")
    ranked = table.copy()
    ranked.insert(0, "rank", ranks)
    return ranked.sort_values("rank", kind="stable").reset_index(drop=True)


def compare_groups(ranked, measure, first, baseline):
    if first == baseline:
        raise ValueError("Choose two different groups.")

    a, b = ranked.iloc[first], ranked.iloc[baseline]
    x, y = float(a[measure]), float(b[measure])
    difference = x - y
    if not math.isfinite(difference):
        raise ValueError("A finite value is required in both groups.")

    relative = None
    if measure != "margin_pct" and y > 0:
        change = difference / y * 100
        if math.isfinite(change):
            relative = change

    def label(row):
        return None if pd.isna(row.group_label) else str(row.group_label)

    return {
        "measure": measure,
        "group_a": label(a),
        "value_a": x,
        "baseline_b": label(b),
        "value_b": y,
        "difference_a_minus_b": difference,
        "unit": "percentage points" if measure == "margin_pct" else "measure units",
        "relative_difference_pct": relative,
    }


def build_report(table, query, fields, group, source, metadata, metrics,
                 issues=(), measure=None, comparison=None, approval=None):
    rows = table.astype(object).where(table.notna(), None).to_dict("records")
    return {
        "source": source,
        "file": metadata.get("file_name"),
        "worksheet": metadata.get("sheet_name"),
        "original_sha256": metadata.get("file_hash"),
        "approval_utc": approval if source == "Approved copy" else None,
        "group_by": None if group is None else str(group),
        "rank_by": measure,
        "overall_kpis": metrics,
        "warnings": list(issues),
        "comparison": comparison,
        "rows": rows,
        "fields": fields,
        "sql": query,
        "notes": (
            "Ranks run from highest to lowest. Ties share a rank. "
            "Missing measures have no rank. Distinct counts can overlap across groups. "
            "Difference = A minus B. Relative difference = 100 × difference / B "
            "when B is positive and the measure is not margin. "
            "Margin differences use percentage points. Missing results appear as null in JSON."
        ),
    }


def html_report(report):
    def safe(value):
        return "—" if value is None else escape(str(value))

    def grid(items):
        return pd.DataFrame(items).to_html(
            index=False, escape=True, border=0, na_rep="—",
            float_format=lambda v: f"{v:,.4f}".rstrip("0").rstrip(".")
        )

    def pairs(values):
        return grid([{"Field": k.replace("_", " "), "Value": safe_value}
                     for k, safe_value in values.items()])

    details = {k: report[k] for k in (
        "source", "file", "worksheet", "original_sha256",
        "approval_utc", "group_by", "rank_by"
    )}
    parts = [
        '<!doctype html><html lang="en"><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<title>AnalystAI business report</title><style>',
        'body{font:16px/1.5 system-ui;color:#173449;margin:4% auto;width:92%;max-width:1150px}',
        'h2{color:#09665f}table{border-collapse:collapse;width:100%}th,td{padding:7px 12px;',
        'text-align:left;border-bottom:1px solid #d6e2e8;overflow-wrap:anywhere}',
        'th{background:#e3f3f1}pre,div{overflow:auto}pre{background:#f0f5f8;padding:16px}',
        '</style><body><h1>AnalystAI business report</h1>',
        pairs(details), '<h2>Overall KPIs</h2>', pairs(report["overall_kpis"]),
    ]
    for warning in report["warnings"]:
        parts.append(f"<p>{safe(warning)}</p>")
    if report["comparison"]:
        parts.extend(["<h2>Group comparison</h2>", pairs(report["comparison"])])
    parts.extend([
        "<h2>SQL results</h2><div>", grid(report["rows"]), "</div>",
        f'<p>{safe(report["notes"])}</p>', "<h2>Column mapping</h2>",
        grid(report["fields"]), f'<pre>{safe(report["sql"])}</pre></body></html>'
    ])
    return "".join(parts)


def render_business_report(table, query, fields, group, source, metadata, metrics, issues):
    import streamlit as st

    st.subheader("Business comparisons and reports")
    if len(table) > 2000:
        st.info("Choose a grouping with at most 2,000 groups for report previews and exports.")
        return

    measure = comparison = None
    result = table
    if group is not None:
        options = [c for c in table if c != "group_label"]
        measure = st.selectbox(
            "Rank by", options,
            index=options.index("total_sales") if "total_sales" in options else 0,
        )
        result = rank_groups(table, measure)
        st.dataframe(result[["rank", "group_label", measure]], hide_index=True, width="stretch")
        valid = result.index[result[measure].notna()].tolist()
        if len(valid) >= 2:
            def title(i):
                label = result.at[i, "group_label"]
                return f"{i + 1} · " + ("(missing)" if pd.isna(label) else str(label))

            left, right = st.columns(2)
            key = f"{st.session_state.business_version}_{group}_{measure}"
            a = left.selectbox("Group A", valid, format_func=title, key="a_" + key)
            others = [i for i in valid if i != a]
            b = right.selectbox("Baseline B", others, format_func=title, key="b_" + key)
            try:
                comparison = compare_groups(result, measure, a, b)
            except ValueError as error:
                st.warning(str(error))
                return

            diff = comparison["difference_a_minus_b"]
            pct = comparison["relative_difference_pct"]
            suffix = " percentage points" if measure == "margin_pct" else ""
            st.metric("Difference (A − B)", f"{diff:+,.2f}{suffix}")
            if pct is not None:
                st.write(f"Relative difference from B: {pct:+.2f}%")
            elif not suffix:
                st.caption("Relative difference requires a positive baseline and finite result.")
        else:
            st.info("Choose a measure with at least two available groups for a comparison.")
    else:
        st.caption("Select a grouping above to compare two groups.")

    approval = (st.session_state.get("approved_cleaning") or {}).get("report", {}).get("approved_utc")
    report = build_report(result, query, fields, group, source, metadata, metrics,
                          issues, measure, comparison, approval)
    st.caption("Downloads include group labels, source details, SQL and overall KPIs.")
    left, right = st.columns(2)
    left.download_button("Business report (HTML)", html_report(report),
                         "business_report.html", "text/html")
    right.download_button("Business report (JSON)", json.dumps(report, indent=2, allow_nan=False),
                          "business_report.json", "application/json")
