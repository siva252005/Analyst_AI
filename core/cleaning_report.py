"""Phase 4 — compare approved copies and export the results."""

import csv
import json
from datetime import datetime, timezone
from io import BytesIO, StringIO

import pandas as pd
import streamlit as st
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font, PatternFill

from core.profiler import build_profile


def metrics(frame):
    profile = build_profile(frame)
    summary = profile["summary"]
    return {
        "Rows": summary["rows"],
        "Columns": summary["columns"],
        "Missing cells": summary["missing_cells"],
        "Extra duplicate rows": summary["duplicate_rows"],
        "Empty columns": sum(c["Type"] == "Empty" for c in profile["columns"]),
        "Constant columns": sum(c["Constant"] for c in profile["columns"]),
        "Flagged numeric cells": sum(
            c["Outliers"] or 0 for c in profile["numeric"]
        ),
        "Quality score": summary["quality_score"],
    }


def make_report(original, cleaned, metadata, actions):
    before = metrics(original)
    after = metrics(cleaned)
    baseline = before["Quality score"]
    delta = round(after["Quality score"] - baseline, 2)

    return {
        "approved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": dict(metadata),
        "before": before,
        "after": after,
        "score_change_points": delta,
        "relative_change_pct": (
            round(100 * delta / baseline, 2) if baseline else None
        ),
        "score_rule": "70% cell completeness + 30% full-row uniqueness",
        "actions": list(actions),
    }


def csv_bytes(frame):
    # Prefix spreadsheet-sensitive text in CSV. Keep negative numbers numeric.
    def protect(value):
        if pd.isna(value):
            return ""
        if isinstance(value, str) and value.lstrip().startswith(
            ("=", "+", "-", "@")
        ):
            return "'" + value
        return value

    buffer = StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow([protect(v) for v in frame.columns])
    for row in frame.itertuples(index=False, name=None):
        writer.writerow([protect(v) for v in row])
    return buffer.getvalue().encode("utf-8-sig")


def excel_bytes(frame):
    if len(frame) >= 1048576 or len(frame.columns) > 16384:
        raise ValueError(
            "This table exceeds Excel's sheet size. Use CSV instead."
        )

    book = Workbook(write_only=True)
    sheet = book.create_sheet("Cleaned data")
    sheet.freeze_panes = "A2"
    sheet.sheet_format.defaultColWidth = 20

    def cell(value, header=False):
        if pd.isna(value):
            value = None
        if isinstance(value, int) and abs(value) >= 10**15:
            value = str(value)
        if isinstance(value, str) and len(value) > 32767:
            raise ValueError(
                "A cell exceeds Excel's text limit. Use CSV instead."
            )
        item = WriteOnlyCell(sheet, value=value)
        if isinstance(value, str):
            item.data_type = "s"
        if header:
            item.font = Font(bold=True, color="FFFFFF")
            item.fill = PatternFill("solid", fgColor="125B63")
        return item

    sheet.append([cell(name, True) for name in frame.columns])
    for row in frame.itertuples(index=False, name=None):
        sheet.append([cell(v) for v in row])

    buffer = BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def render_report(approved, history):
    report = approved["report"]
    data = approved["data"]
    before, after = report["before"], report["after"]

    st.divider()
    st.header("Cleaning results")
    left, middle, right = st.columns(3)
    left.metric("Original quality", before["Quality score"])
    middle.metric(
        "Cleaned quality",
        after["Quality score"],
        f"{report['score_change_points']:+.2f} points",
    )
    relative = report["relative_change_pct"]
    right.metric(
        "Relative change", f"{relative:+.2f}%" if relative is not None else "N/A"
    )

    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Metric": name,
                    "Before": old,
                    "After": after[name],
                    "Change": round(after[name] - old, 2),
                }
                for name, old in before.items()
            ]
        ),
        hide_index=True,
        width="stretch",
    )
    st.caption(
        "The score measures completeness and uniqueness. Outlier flags are recomputed after cleaning."
    )

    st.subheader("Cleaning history")
    st.caption(
        "Approval times are in UTC. History covers this file and worksheet until reset or source change."
    )
    for entry in reversed(history):
        with st.expander(
            f"Approval {entry['approval']} · {entry['approved_utc']}",
            expanded=entry is history[-1],
        ):
            for number, action in enumerate(entry["actions"], 1):
                st.text(f"{number}. {action}")

    st.subheader("Download approved results")
    st.caption(
        "CSV prefixes formula-like text with an apostrophe. Excel keeps it as literal text. The JSON history may contain replacement values."
    )
    st.download_button(
        "Cleaned CSV",
        csv_bytes(data),
        "cleaned.csv",
        "text/csv",
        on_click="ignore",
    )
    st.download_button(
        "Cleaning report (JSON)",
        json.dumps(
            {"current": report, "history": history},
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        ).encode("utf-8"),
        "cleaning_report.json",
        "application/json",
        on_click="ignore",
    )

    try:
        workbook = excel_bytes(data)
    except Exception as error:
        st.warning(f"Excel export failed. CSV and JSON remain available. {error}")
    else:
        st.download_button(
            "Cleaned Excel",
            workbook,
            "cleaned.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            on_click="ignore",
        )
