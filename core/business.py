"""Phase 6 — calculate business metrics on the active table."""

import math
import re

import pandas as pd


ALIASES = {
    "Sales": {"sales", "revenue", "salesamount", "totalsales", "netsales"},
    "Cost": {"cost", "totalcost", "cogs", "costofgoodssold"},
    "Units": {"units", "unitsold", "unitssold", "qty", "quantity"},
    "Order ID": {"order", "orderid", "ordernumber", "invoiceno", "invoiceid"},
    "Customer ID": {"customerid", "clientid", "customerno"},
}


def suggest_columns(columns):
    """Choose only unambiguous matches, ignoring spaces and punctuation."""
    result = {}
    for role, aliases in ALIASES.items():
        hits = [
            col for col in columns
            if re.sub(r"[^a-z0-9]", "", str(col).lower()) in aliases
        ]
        result[role] = hits[0] if len(hits) == 1 else None
    return result


def calculate_kpis(data, mapping):
    """Require complete inputs for each metric. Keep unrelated metrics available."""
    if data.empty or not data.columns.is_unique:
        raise ValueError("Use a nonempty table with unique column names.")

    selected = [col for col in mapping.values() if col is not None]
    if len(set(selected)) != len(selected):
        raise ValueError("Choose a different column for each role.")
    if any(col not in data.columns for col in selected):
        raise ValueError("Check the selected columns.")

    totals = {}
    issues = []
    metrics = {}

    for role in ALIASES:
        col = mapping.get(role)
        if col is None:
            continue

        series = data[col]
        if role.endswith("ID"):
            ids = series.astype("string").str.strip()
            missing = int((ids.isna() | ids.eq("")).sum())
            if missing:
                issues.append(f"{col} has {missing} missing IDs. Related metrics are unavailable.")
            else:
                label = "Orders" if role == "Order ID" else "Customers"
                metrics[label] = int(ids.nunique())
            continue

        dtype = series.dtype
        if (
            pd.api.types.is_bool_dtype(dtype)
            or pd.api.types.is_datetime64_any_dtype(dtype)
            or pd.api.types.is_timedelta64_dtype(dtype)
            or pd.api.types.is_complex_dtype(dtype)
        ):
            issues.append(f"{col} requires a numeric measure.")
            continue

        values = pd.to_numeric(series, errors="coerce")
        bad = int((values.isna() | values.isin([math.inf, -math.inf])).sum())
        if bad:
            issues.append(f"{col} has {bad} missing or invalid values. Related totals are unavailable.")
            continue

        try:
            total = math.fsum(values)
        except OverflowError:
            issues.append(f"{col} exceeds the supported range.")
            continue

        totals[role] = total
        metrics["Total " + role.lower()] = total

    if "Sales" in totals:
        sales = totals["Sales"]
        if "Orders" in metrics:
            metrics["Average order value"] = sales / metrics["Orders"]
        if "Cost" in totals:
            difference = sales - totals["Cost"]
            if math.isfinite(difference):
                metrics["Sales less cost"] = difference
                if sales > 0 and math.isfinite(difference / sales * 100):
                    metrics["Margin (%)"] = difference / sales * 100
                else:
                    issues.append("Margin needs positive sales and a finite result.")
            else:
                issues.append("Sales less cost exceeds the supported range.")

    return metrics, issues


def render_business(data, source, metadata=None):
    import streamlit as st

    st.divider()
    st.header("Business KPIs")
    st.caption(f"{source} · {len(data):,} rows · All rows in the selected table")
    st.write(
        "Check the suggested fields. Sales and cost must be amounts per row "
        "in the same currency. Repeated order totals and unit prices can overstate totals."
    )

    metadata = metadata or {}
    context = (
        metadata.get("file_hash"), metadata.get("sheet_name"),
        source, tuple(data.columns), metadata.get("approval_utc")
    )
    if st.session_state.get("business_context") != context:
        st.session_state.business_context = context
        st.session_state.business_version = st.session_state.get("business_version", 0) + 1

    suggestions = suggest_columns(data.columns)
    options = [None, *data.columns]
    mapping = {}
    columns = st.columns(3)

    for i, (role, default) in enumerate(suggestions.items()):
        mapping[role] = columns[i % 3].selectbox(
            role,
            options,
            index=options.index(default),
            format_func=lambda value: "Skip" if value is None else str(value),
            key=f"business_{st.session_state.business_version}_{i}",
        )

    try:
        metrics, issues = calculate_kpis(data, mapping)
    except ValueError as error:
        st.warning(str(error))
        return

    for issue in issues:
        st.warning(issue)

    if not metrics:
        st.info("Select a usable measure or identifier to see KPIs.")
        return

    cards = st.columns(3)
    for i, (label, value) in enumerate(metrics.items()):
        if label in ("Orders", "Customers"):
            display = f"{value:,}"
        elif label == "Margin (%)":
            display = f"{value:,.2f}%"
        else:
            display = f"{value:,.2f}"
        cards[i % 3].metric(label, display)

    with st.expander("Check KPI calculations"):
        st.write("Totals sum all rows. Orders and customers count distinct IDs after trimming spaces.")
        st.write("Average order value = total sales / distinct orders.")
        st.write("Sales less cost = total sales − total cost. Margin = 100 × difference / total sales.")
        st.caption(
            "Only interpret this as gross margin if Cost represents cost of goods sold. "
            "Missing inputs block dependent metrics. No automatic deduplication is applied."
        )

    from core.sql_analytics import render_sql

    render_sql(data, source, mapping, metrics, metadata, issues)

    from core.query_planner import render_planner

    render_planner(data, source, mapping, metrics, metadata)
