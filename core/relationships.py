"""Phase 5 — compare columns from the same active table."""

from itertools import combinations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def numeric_pairs(df, fields):
    numbers = df[fields].astype(float).replace([np.inf, -np.inf], np.nan)
    matrix = numbers.corr(method="pearson", min_periods=3)
    records = []

    for x, y in combinations(fields, 2):
        r = matrix.at[x, y]
        count = int(numbers[[x, y]].dropna().shape[0])
        if pd.notna(r) and abs(r) >= 0.7 and count >= 10:
            records.append(
                {
                    "First": str(x),
                    "Second": str(y),
                    "Pearson r": round(float(r), 4),
                    "Pairs": count,
                }
            )

    records.sort(key=lambda result: -abs(result["Pearson r"]))
    return numbers, matrix, records


def grouped(df, category, measure):
    clean = df[[category, measure]].copy()
    clean[measure] = (
        clean[measure].astype(float).replace([np.inf, -np.inf], np.nan)
    )
    clean = clean.dropna()
    summary = (
        clean.groupby(category, observed=True)[measure]
        .agg(["count", "mean", "median", "min", "max", "sum"])
        .sort_values("count", ascending=False)
    )
    return clean, summary


def cross_counts(df, first, second):
    valid = df[[first, second]].dropna()
    return pd.crosstab(valid[first], valid[second])


def heatmap(frame, title, correlation=False):
    trace = go.Heatmap(
        x=list(map(str, frame.columns)),
        y=list(map(str, frame.index)),
        z=frame.to_numpy().tolist(),
        colorscale="RdBu_r" if correlation else "Teal",
        zmin=-1 if correlation else 0,
        zmax=1 if correlation else None,
        texttemplate="%{z:.2f}" if correlation else "%{z:.0f}",
        hoverongaps=False,
        hovertemplate="%{y} × %{x}<br>%{z}<extra></extra>",
    )
    chart = go.Figure(trace)
    chart.update_layout(title=title, height=max(340, 35 * len(frame) + 140))
    chart.update_yaxes(type="category", autorange="reversed")
    chart.update_xaxes(type="category")
    st.plotly_chart(chart, width="stretch")


def show_numeric(data, numeric, categories):
    fields = st.multiselect(
        "Numeric columns", numeric, default=numeric[:6], max_selections=10
    )
    if len(fields) < 2:
        st.info("Select at least two numeric columns.")
        return

    numbers, matrix, strong = numeric_pairs(data, fields)
    st.caption(
        "Pearson correlation uses finite pairs for each cell. Blank cells indicate no variation or fewer than 3 pairs. Exclude numeric IDs from interpretation."
    )
    heatmap(matrix, "Correlation matrix", True)

    st.markdown("**Strong linear relationships**")
    st.caption(
        "Screening rule • absolute r ≥ 0.70 with at least 10 pairs. Correlation alone cannot establish cause."
    )
    if strong:
        st.dataframe(pd.DataFrame(strong), hide_index=True, width="stretch")
    else:
        st.info("No pair meets the screening rule.")

    x = st.selectbox("Horizontal axis", fields)
    y = st.selectbox("Vertical axis", [f for f in fields if f != x])
    pair = numbers[[x, y]].dropna()
    r = matrix.at[x, y]
    label = "undefined" if pd.isna(r) else f"{r:.4f}"
    st.caption(
        f"{len(pair):,} usable pairs · {len(data)-len(pair):,} excluded rows · Pearson r = {label}"
    )
    if pair.empty:
        return

    group = st.selectbox(
        "Color points by",
        [None] + categories,
        format_func=lambda c: "No grouping" if c is None else str(c),
    )
    sample = pair.sample(5000, random_state=42) if len(pair) > 5000 else pair
    if len(sample) < len(pair):
        st.caption(
            "Scatter plot shows 5,000 sampled pairs. Statistics use every usable pair."
        )

    chart = go.Figure()
    if group is None:
        groups = [("All rows", sample)]
    else:
        labels = data.loc[sample.index, group].astype("string")
        groups = sample.groupby(labels, dropna=False)
    for name, points in groups:
        chart.add_scatter(
            x=points[x].tolist(),
            y=points[y].tolist(),
            name="Missing" if pd.isna(name) else str(name),
            mode="markers",
            marker={"size": 8, "opacity": 0.65},
        )
    chart.update_layout(
        xaxis_title=str(x), yaxis_title=str(y), showlegend=group is not None
    )
    st.plotly_chart(chart, width="stretch")


def show_grouped(data, categories, numeric):
    category = st.selectbox("Group by", categories)
    measure = st.selectbox("Measure", numeric)
    clean, table = grouped(data, category, measure)
    st.caption(
        f"{len(clean):,} usable rows · {len(data)-len(clean):,} excluded rows"
    )
    if clean.empty:
        st.info("No complete rows for this comparison.")
        return
    stat = st.selectbox(
        "Compare groups using", ["mean", "median", "sum", "count"]
    )
    chart = go.Figure(
        go.Bar(
            x=list(map(str, table.index)),
            y=table[stat].tolist(),
            marker_color="#168C85",
        )
    )
    chart.update_layout(
        title=f"{stat.title()} of {measure} by {category}",
        yaxis_title=stat.title(),
        xaxis_type="category",
    )
    st.plotly_chart(chart, width="stretch")
    st.dataframe(table, width="stretch")


def show_categories(data, categories):
    first = st.selectbox("Row category", categories)
    second = st.selectbox(
        "Column category", [c for c in categories if c != first]
    )
    counts = cross_counts(data, first, second)
    if counts.empty:
        st.info("No complete pairs for these columns.")
        return
    total = int(counts.to_numpy().sum())
    st.caption(f"{total:,} complete pairs · {len(data)-total:,} excluded rows")
    heatmap(counts, f"Row counts by {first} and {second}")
    st.dataframe(counts, width="stretch")


def render_relationships(data, kinds):
    st.subheader("Explore relationships")
    numeric = [c for c, k in kinds.items() if k == "Numeric"]
    categories = [
        c
        for c, k in kinds.items()
        if k in ("Categorical / text", "Boolean") and 1 <= data[c].nunique() <= 20
    ]
    modes = []
    if len(numeric) >= 2:
        modes.append("Numeric vs numeric")
    if categories and numeric:
        modes.append("Category vs numeric")
    if len(categories) >= 2:
        modes.append("Category vs category")
    st.caption(
        "Categories include text and Boolean columns with 1–20 distinct values. Numeric comparisons require two numeric columns."
    )
    if not modes:
        st.info("No suitable column pair. Try a wider table.")
        return

    mode = st.selectbox("Comparison", modes)
    if mode == "Numeric vs numeric":
        show_numeric(data, numeric, categories)
    elif mode == "Category vs numeric":
        show_grouped(data, categories, numeric)
    else:
        show_categories(data, categories)
