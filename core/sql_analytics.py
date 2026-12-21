"""Phase 6 — local SQL summaries using fixed query templates."""

import math

import duckdb
import pandas as pd


# Only these internal names appear in SQL. Uploaded headers stay in Pandas.
FIELDS = {
    "Sales": ("sales_amount", "Total sales"),
    "Cost": ("cost_amount", "Total cost"),
    "Units": ("units_sold", "Total units"),
    "Order ID": ("order_key", "Orders"),
    "Customer ID": ("customer_key", "Customers"),
}


def run_summary(data, mapping, metrics, group=None):
    """Use the active table and the same valid roles as the KPI cards."""
    frame = pd.DataFrame(index=data.index)
    fields = ["COUNT(*) AS row_count"]
    available = set()

    if group is not None:
        frame["group_label"] = data[group].astype("string")
        fields.insert(0, "group_label")

    for role, (alias, label) in FIELDS.items():
        if label not in metrics:
            continue

        series = data[mapping[role]]
        available.add(role)
        if role.endswith("ID"):
            frame[alias] = series.astype("string").str.strip()
            fields.append(f"COUNT(DISTINCT {alias}) AS {alias.split('_')[0]}s")
        else:
            frame[alias] = pd.to_numeric(series, errors="raise").astype(float)
            fields.append(f"FSUM({alias}) AS total_{role.lower()}")

    if not available:
        raise ValueError("Choose at least one valid business field.")

    if {"Sales", "Order ID"} <= available:
        fields.append(
            "FSUM(sales_amount) / NULLIF(COUNT(DISTINCT order_key), 0) "
            "AS average_order_value"
        )

    if {"Sales", "Cost"} <= available:
        difference = "(FSUM(sales_amount) - FSUM(cost_amount))"
        fields.append(difference + " AS sales_less_cost")
        fields.append(
            f"CASE WHEN FSUM(sales_amount) > 0 THEN {difference} "
            "/ FSUM(sales_amount) * 100 END AS margin_pct"
        )

    query = "SELECT\n    " + ",\n    ".join(fields) + "\nFROM active_data"
    if group is not None:
        sort = "total_sales" if "Sales" in available else "row_count"
        query += f"\nGROUP BY group_label\nORDER BY {sort} DESC, group_label NULLS LAST"

    with duckdb.connect(":memory:", config={"enable_external_access": "false"}) as db:
        db.register("active_data", frame)
        result = db.execute(query).fetchdf()

    for name in result.select_dtypes(include="number"):
        if result[name].isin([math.inf, -math.inf]).any():
            raise ValueError("A SQL result exceeds the supported numeric range.")
    return result, query


def render_sql(data, source, mapping, metrics, metadata=None, issues=()):
    import streamlit as st

    st.divider()
    st.header("SQL analytics")
    st.caption(f"DuckDB · {source} · {len(data):,} rows")

    if not st.toggle("Run SQL analytics", key="business_sql"):
        return

    choices = [col for col in data if col not in {
        mapping.get("Sales"), mapping.get("Cost"), mapping.get("Units")
    }]
    group = st.selectbox(
        "Group SQL results by",
        [None, *choices],
        format_func=lambda value: "Overall" if value is None else str(value),
        key=f"sql_group_{st.session_state.business_version}",
    )

    try:
        table, query = run_summary(data, mapping, metrics, group)
    except (duckdb.Error, ValueError, TypeError, OverflowError) as error:
        st.warning(f"SQL summary unavailable. {error}")
        return

    st.dataframe(table, hide_index=True, width="stretch")
    if group is not None:
        st.caption(
            "Missing labels form their own group. Distinct IDs are counted within "
            "each group. An order spanning groups may appear in more than one count."
        )

    with st.expander("View SQL and column mapping"):
        st.code(query, language="sql")
        pairs = [
            {"SQL field": alias, "Dataset column": str(mapping[role])}
            for role, (alias, label) in FIELDS.items() if label in metrics
        ]
        if group is not None:
            pairs.append({"SQL field": "group_label", "Dataset column": str(group)})
        st.dataframe(pd.DataFrame(pairs), hide_index=True, width="stretch")
        st.caption(
            "active_data is an in-memory table. Only valid KPI roles are included. "
            "Margin is blank when group sales are zero or negative."
        )

    from core.business_report import render_business_report

    render_business_report(
        table, query, pairs, group, source, metadata or {}, metrics, issues
    )
