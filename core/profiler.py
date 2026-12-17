"""Read-only profiling. No LLM, network calls or data cleaning."""
import math
import numpy as np
import pandas as pd
from pandas.api import types


def column_kind(s):
    if s.dropna().empty:
        return "Empty"
    if types.is_bool_dtype(s):
        return "Boolean"
    if types.is_datetime64_any_dtype(s):
        return "Datetime"
    if types.is_numeric_dtype(s):
        return "Numeric"
    return "Categorical / text"


def build_profile(df):
    """Return a JSON-compatible profile of the entire selected table."""
    if df.empty:
        raise ValueError("Select a table with at least one row and column.")
    rows, cols = df.shape
    duplicates = int(df.duplicated(keep="first").sum())
    missing = int(df.isna().sum().sum())
    completeness = 1 - missing / df.size
    uniqueness = 1 - duplicates / rows
    summary = {
        "rows": rows, "columns": cols, "missing_cells": missing,
        "duplicate_rows": duplicates,
        "completeness_pct": round(100 * completeness, 2),
        "unique_rows_pct": round(100 * uniqueness, 2),
        "quality_score": round(100 * (0.7 * completeness + 0.3 * uniqueness), 2)
    }
    columns, stats = [], []
    for name, s in df.items():
        kind = column_kind(s)
        count = int(s.isna().sum())
        unique = int(s.nunique(dropna=True))
        columns.append({
            "Column": str(name), "Type": kind, "Dtype": str(s.dtype),
            "Missing": count, "Missing %": round(100 * count / rows, 2),
            "Distinct": unique, "Constant": unique == 1
        })
        if kind != "Numeric":
            continue
        values = s.dropna().astype(float)
        x = values[np.isfinite(values)]
        record = {"Column": str(name), "Finite": len(x),
                  "Infinite": len(values) - len(x), "Outliers": None}
        if len(x):
            q1, median, q3 = x.quantile([0.25, 0.5, 0.75])
            for key, v in [("Min", x.min()), ("Q1", q1), ("Median", median),
                           ("Mean", x.mean()), ("Q3", q3), ("Max", x.max()),
                           ("Sample SD", x.std())]:
                record[key] = float(v) if math.isfinite(v) else None
            if len(x) >= 4:
                spread = q3 - q1
                low, high = q1 - 1.5 * spread, q3 + 1.5 * spread
                if math.isfinite(low) and math.isfinite(high):
                    record.update({"Lower fence": float(low), "Upper fence": float(high),
                                   "Outliers": int(((x < low) | (x > high)).sum())})
        stats.append(record)
    return {"summary": summary, "columns": columns, "numeric": stats}


def render_profile(df, metadata):
    """Display the report below the Phase 2 preview."""
    import json
    import streamlit as st

    st.header("Automated data profile")
    report = build_profile(df)
    summary = report["summary"]
    a, b, c, d = st.columns(4)
    a.metric("Quality / 100", summary["quality_score"])
    b.metric("Missing cells", summary["missing_cells"])
    c.metric("Extra duplicate rows", summary["duplicate_rows"])
    d.metric("Constant columns", sum(col["Constant"] for col in report["columns"]))
    st.caption("70% cell completeness + 30% distinct rows. This score cannot establish accuracy.")
    st.subheader("Column profile")
    st.dataframe(pd.DataFrame(report["columns"]), hide_index=True)
    st.caption("Distinct and constant ignore missing values. Empty means all values are missing.")
    if report["numeric"]:
        st.subheader("Numeric statistics and potential outliers")
        st.dataframe(pd.DataFrame(report["numeric"]), hide_index=True)
        st.caption("Statistics use finite values. Outliers fall outside the 1.5 × IQR fences. "
                   "A blank count means the check was skipped. Review numeric IDs separately.")
    else:
        st.info("No numeric columns to summarize.")
    report["source"] = metadata
    report["rules"] = {
        "score": "70% cell completeness + 30% distinct rows",
        "duplicates": "Exact full-row matches after first occurrence",
        "missing": "Pandas isna after loading",
        "outliers": "Outside Q1 - 1.5 IQR or Q3 + 1.5 IQR, minimum four finite values"
    }
    st.download_button("Download profile (JSON)", json.dumps(report, indent=2, allow_nan=False),
                       file_name="analystai_profile.json", mime="application/json")
