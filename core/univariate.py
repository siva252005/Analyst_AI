"""Phase 5 — explore one column at a time without changing either table."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.business import render_business
from core.eda_report import render_eda_report
from core.profiler import column_kind
from core.relationships import render_relationships


def numeric_summary(series):
    """Only finite values contribute to the charts and sample statistics."""
    observed = series.dropna().astype(float)
    values = observed[np.isfinite(observed)]
    n = len(values)
    varied = values.nunique() > 1

    summary = {
        "Finite values": n,
        "Infinite values excluded": len(observed) - n,
        "Minimum": values.min() if n else None,
        "Mean": values.mean() if n else None,
        "Median": values.median() if n else None,
        "Maximum": values.max() if n else None,
        "Sample standard deviation": values.std() if n >= 2 else None,
        "Skewness": values.skew() if varied and n >= 3 else None,
        "Excess kurtosis": values.kurt() if varied and n >= 4 else None,
    }
    return values, summary


def frequency_table(series):
    """Use non-missing observations as the denominator for percentages."""
    counts = series.dropna().value_counts()
    counts = counts[counts > 0]
    result = pd.DataFrame(
        {
            "Value": [str(value) for value in counts.index],
            "Count": counts.to_numpy(dtype=int),
        }
    )
    result["Share (%)"] = (100 * result["Count"] / max(1, int(counts.sum()))).round(
        2
    )
    return result


def show_numbers(series):
    values, stats = numeric_summary(series)
    if values.empty:
        st.info("No finite numbers to plot.")
        return

    def display(value):
        if value is None or not np.isfinite(value):
            return "N/A"
        return f"{value:,.4f}".rstrip("0").rstrip(".")

    st.dataframe(
        pd.DataFrame(
            {
                "Statistic": list(stats),
                "Value": [display(v) for v in stats.values()],
            }
        ),
        hide_index=True,
        width="stretch",
    )
    st.caption(
        "Skewness needs three finite observations and excess kurtosis needs four. Both require variation. Numeric IDs can be viewed as categories."
    )

    histogram = go.Figure(go.Histogram(x=values.tolist(), marker_color="#168C85"))
    histogram.update_layout(
        title="Distribution",
        xaxis_title=str(series.name),
        yaxis_title="Rows",
        bargap=0.06,
        height=335,
    )

    box = go.Figure(
        go.Box(
            x=values.tolist(),
            name=str(series.name),
            marker_color="#4982D1",
            quartilemethod="linear",
            boxpoints="outliers",
        )
    )
    box.update_layout(title="Median, spread and potential outliers", height=265)

    st.plotly_chart(histogram, width="stretch")
    st.plotly_chart(box, width="stretch")


def show_frequencies(series):
    table = frequency_table(series)
    top = table.head(20)
    st.caption(
        f"Showing {len(top)} of {len(table)} distinct values. Percentages use all non-missing rows."
    )
    chart = go.Figure(
        go.Bar(
            x=top["Count"].tolist(),
            y=top["Value"].tolist(),
            orientation="h",
            marker_color="#168C85",
            text=top["Count"].tolist(),
        )
    )
    chart.update_layout(
        title="Most frequent values",
        xaxis_title="Rows",
        height=max(270, 32 * len(top) + 110),
    )
    chart.update_yaxes(type="category", autorange="reversed", automargin=True)
    st.plotly_chart(chart, width="stretch")
    st.dataframe(top, hide_index=True, width="stretch")


def render_univariate(df, cleaned_df=None, metadata=None):
    st.divider()
    st.header("Exploratory data analysis")

    data = df
    source = "Original"
    if cleaned_df is not None:
        source = st.radio(
            "Analysis source", ["Approved copy", "Original"], horizontal=True
        )
        if source == "Approved copy":
            data = cleaned_df

    st.caption(f"{source} · {len(data):,} rows · {len(data.columns)} columns")
    if data.empty:
        st.info("This table has no observations.")
        return

    kinds = {col: column_kind(data[col]) for col in data}
    render_charts(data, kinds)
    render_eda_report(data, source, metadata, kinds)
    render_business(data, source, metadata)


def render_charts(data, kinds):
    if st.toggle("Compare columns"):
        render_relationships(data, kinds)
        return

    first = next(
        (i for i, kind in enumerate(kinds.values()) if kind == "Numeric"), 0
    )
    col = st.selectbox("Explore a column", list(data.columns), index=first)
    series = data[col]
    kind = kinds[col]

    left, middle, right = st.columns(3)
    left.metric("Detected type", "Text" if kind == "Categorical / text" else kind)
    middle.metric("Missing", int(series.isna().sum()))
    right.metric("Distinct values", int(series.nunique()))

    if kind == "Empty":
        st.info("All values are missing. Select another column.")
        return

    if kind == "Numeric" and not st.checkbox("View as categories"):
        show_numbers(series)
    else:
        show_frequencies(series)
