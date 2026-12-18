"""Phase 5 — evidence for the selected table, with offline HTML and JSON exports."""

import json
import math
from html import escape

import numpy as np
import pandas as pd
import streamlit as st

from core.profiler import column_kind
from core.relationships import grouped, numeric_pairs


def finite(value):
    return float(value) if pd.notna(value) and math.isfinite(value) else None


def describe_numbers(series):
    x = series.dropna().astype(float)
    valid = x[np.isfinite(x)]
    n = len(valid)
    skew = finite(valid.skew()) if n >= 3 and valid.nunique() > 1 else None
    shape = "Insufficient variation or data"
    if skew is not None:
        shape = (
            "Right-skewed"
            if skew > 0.5
            else "Left-skewed" if skew < -0.5 else "Low skew"
        )
    return {
        "Column": str(series.name),
        "Finite": n,
        "Excluded": len(series) - n,
        "Mean": finite(valid.mean()),
        "Median": finite(valid.median()),
        "Skewness": skew,
        "Shape": shape,
    }


def build_eda(
    data,
    source,
    metadata=None,
    approval=None,
    fields=None,
    category=None,
    measure=None,
):
    metadata = metadata or {}
    kinds = {col: column_kind(data[col]) for col in data}
    numbers = [c for c in data if kinds[c] == "Numeric"]
    if fields is None:
        fields = numbers[:10]

    numeric = [describe_numbers(data[c]) for c in fields]
    leaders, skipped = [], []
    for col in data:
        if kinds[col] not in ("Categorical / text", "Boolean"):
            continue
        values = data[col].dropna()
        if values.nunique() > 20:
            skipped.append(str(col))
            continue
        counts = values.value_counts()
        winners = counts[counts == counts.max()]
        leaders.append(
            {
                "Column": str(col),
                "Leading values": " / ".join(map(str, winners.index)),
                "Tied values": len(winners) if len(winners) > 1 else 0,
                "Count each": int(counts.max()),
                "Non-missing": len(values),
                "Share each (%)": round(100 * int(counts.max()) / len(values), 2),
            }
        )

    pairs = numeric_pairs(data, fields)[2] if len(fields) >= 2 else []
    notes = []
    if pairs:
        first = pairs[0]
        notes.append(
            f"Strongest screened pair by absolute correlation: {first['First']} and {first['Second']} (r = {first['Pearson r']:.4f}, {first['Pairs']} pairs)."
        )
    else:
        notes.append(
            "No selected pair meets both the strength and sample-size rules."
        )
    for row in leaders:
        if row["Tied values"]:
            notes.append(
                f"{row['Column']} has {row['Tied values']} joint leaders with {row['Count each']} rows each."
            )
        else:
            notes.append(
                f"{row['Column']} — {row['Leading values']} occurs in {row['Count each']} of {row['Non-missing']} recorded rows ({row['Share each (%)']:.2f}%)."
            )

    groups = []
    if category is not None and measure is not None:
        _, table = grouped(data, category, measure)
        for label, row in table.sort_values("mean", ascending=False).iterrows():
            groups.append(
                {
                    "Category": str(category),
                    "Group": str(label),
                    "Measure": str(measure),
                    "Rows": int(row["count"]),
                    "Mean": finite(row["mean"]),
                }
            )
        if groups and groups[0]["Mean"] is not None:
            top = groups[0]["Mean"]
            names = [r["Group"] for r in groups if r["Mean"] == top]
            notes.insert(
                0,
                f"Highest mean {measure} by {category}: {', '.join(names)} ({top:,.2f}).",
            )
        else:
            notes.insert(0, "No usable group means for this selection.")

    return {
        "source": source,
        "file": metadata.get("file_name"),
        "worksheet": metadata.get("sheet_name"),
        "original_sha256": metadata.get("file_hash"),
        "approval_utc": approval if source == "Approved copy" else None,
        "rows": len(data),
        "columns": len(data.columns),
        "missing_cells": int(data.isna().sum().sum()),
        "numeric_selection": [str(c) for c in fields],
        "high_cardinality_skipped": skipped,
        "findings": notes,
        "numeric": numeric,
        "leaders": leaders,
        "relationships": pairs,
        "group_means": groups,
        "rules": "Numeric summaries use finite values. Sample skewness above 0.5 indicates right skew and below −0.5 indicates left skew. Categories use non-missing rows and up to 20 distinct labels. Group means use complete, finite pairs. Pearson screening requires at least 10 finite pairs and |r| ≥ 0.70. Exclude numeric IDs. Correlation does not establish causation.",
    }


SECTIONS = [
    ("numeric", "Distributions"),
    ("leaders", "Most frequent values"),
    ("relationships", "Strong linear relationships"),
    ("group_means", "Group means"),
]


def html_report(report):
    def safe(value):
        if value is None:
            return "—"
        if isinstance(value, float):
            value = f"{value:,.4f}".rstrip("0").rstrip(".")
        return escape(str(value))

    parts = [
        """<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>AnalystAI | Exploratory analysis</title>
    <style>
    body{max-width:1080px;margin:4% auto;padding:0 4%;font:16px/1.55 system-ui;color:#172c40}
    header{border-top:6px solid #07766f} h2,small{color:#07766f} h2{break-after:avoid}
    table{width:100%;border-collapse:collapse;font-size:14px} td,th{padding:9px;text-align:left;border-bottom:1px solid #dbe5e7}
    th{background:#e7f5f3} div{overflow:auto} p,td{overflow-wrap:anywhere} li{margin:.45em 0}
    @media print{div{overflow:visible}tr{break-inside:avoid}table{font-size:10px}td,th{padding:4px}}
    </style><header><small>ANALYSTAI / EXPLORATORY ANALYSIS</small>""",
        f"<h1>{safe(report['source'])} · {report['rows']:,} rows · {report['columns']} columns</h1></header>",
        f"<p>File: {safe(report['file'])} · Sheet: {safe(report['worksheet'])} · Missing cells: {report['missing_cells']}</p>",
        f"<p>Original SHA-256: {safe(report['original_sha256'])}<br>Approval UTC: {safe(report['approval_utc'])}</p>",
        "<h2>Findings</h2><ul>",
    ]
    parts.extend(f"<li>{safe(note)}</li>" for note in report["findings"])
    parts.append("</ul>")
    for key, title in SECTIONS:
        rows = report[key]
        if not rows:
            continue
        parts.append(f"<h2>{title}</h2><div><table><thead><tr>")
        parts.extend(f"<th>{safe(k)}</th>" for k in rows[0])
        parts.append("</tr></thead><tbody>")
        for row in rows:
            parts.append(
                "<tr>"
                + "".join(f"<td>{safe(v)}</td>" for v in row.values())
                + "</tr>"
            )
        parts.append("</tbody></table></div>")
    parts.append(
        f"<h2>Method</h2><p>{safe(report['rules'])}</p><p>High-cardinality fields skipped: {safe(', '.join(report['high_cardinality_skipped']) or 'None')}</p></html>"
    )
    return "".join(parts).encode("utf-8")


def render_eda_report(data, source, metadata, kinds):
    st.divider()
    st.subheader("Automated findings and report")
    st.caption(
        "Uses the active table. Report selections are independent of the charts above."
    )
    numbers = [c for c in data if kinds[c] == "Numeric"]
    fields = numbers
    if len(numbers) > 10:
        fields = st.multiselect(
            "Report measures (up to 10)",
            numbers,
            default=numbers[:10],
            max_selections=10,
        )
    categories = [
        c
        for c in data
        if kinds[c] in ("Categorical / text", "Boolean")
        and data[c].nunique() <= 20
    ]
    category = measure = None
    if fields and categories:
        left, right = st.columns(2)
        category = left.radio(
            "Report grouping",
            categories,
            horizontal=True,
            index=next(
                (i for i, c in enumerate(categories) if str(c).lower() == "city"),
                0,
            ),
        )
        index = next(
            (i for i, c in enumerate(fields) if str(c).lower() == "sales"), 0
        )
        measure = right.radio(
            "Report measure", fields, index=index, horizontal=True
        )

    approval = (
        st.session_state.get("approved_cleaning", {})
        .get("report", {})
        .get("approved_utc")
    )
    report = build_eda(
        data, source, metadata, approval, fields, category, measure
    )
    st.caption(
        f"{source} · {report['rows']:,} rows · {report['missing_cells']:,} missing cells"
    )
    for note in report["findings"][:6]:
        st.text(note)

    with st.expander("View supporting calculations"):
        for key, title in SECTIONS:
            if report[key]:
                st.write(title)
                st.dataframe(
                    pd.DataFrame(report[key]), hide_index=True, width="stretch"
                )
        st.caption(report["rules"])
        if report["high_cardinality_skipped"]:
            st.text(
                "High-cardinality fields skipped: "
                + ", ".join(report["high_cardinality_skipped"])
            )

    stem = "eda_cleaned" if source == "Approved copy" else "eda_original"
    a, b = st.columns(2)
    a.download_button(
        "Download EDA (HTML)",
        html_report(report),
        stem + ".html",
        "text/html",
        on_click="ignore",
    )
    b.download_button(
        "Download EDA (JSON)",
        json.dumps(
            report, ensure_ascii=False, indent=2, allow_nan=False
        ).encode(),
        stem + ".json",
        "application/json",
        on_click="ignore",
    )
