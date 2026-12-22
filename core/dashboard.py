"""Phase 10 — chart approved results and explore a separate filtered dashboard."""

from html import escape
import json

import duckdb
import pandas as pd
import plotly.graph_objects as go

from core.llm_client import MODEL, ModelError, _request


def chart_options(table, metric):
    if "Group" not in table or len(table) == 1:
        return ["KPI"]
    labels = table["Group"].astype("string")
    dates = labels.str.fullmatch(r"\d{4}-\d\d-\d\d").fillna(False).all()
    options = ["Bars", "Dots"]
    if dates and pd.to_datetime(labels, format="%Y-%m-%d", errors="coerce").notna().all():
        options.insert(0, "Line")
    return options


def suggest_style(options, metric, size):
    """Send only the metric name, group count and permitted styles."""
    response = _request("/api/chat", {
        "model": MODEL, "stream": False,
        "format": {"type": "object", "properties": {
            "style": {"type": "string", "enum": options}},
            "required": ["style"], "additionalProperties": False},
        "messages": [{"role": "user", "content": (
            f"Choose a chart for {metric} across {size} groups. Allowed: {options}. "
            "Prefer Line for dates when available, Dots for many groups, Bars otherwise. "
            "Return JSON with key style."
        )}],
        "options": {"temperature": 0, "num_predict": 40},
    })
    try:
        message = response["message"]
        if response.get("done") is not True or message["role"] != "assistant":
            raise ValueError
        item = json.loads(message["content"])
        if not isinstance(item, dict) or set(item) != {"style"} or item["style"] not in options:
            raise ValueError
        return item["style"]
    except (KeyError, TypeError, ValueError) as error:
        raise ModelError("No valid style returned. Using automatic selection.") from error


def make_chart(table, metric, group, style, scope):
    if style not in chart_options(table, metric):
        raise ValueError("Unsupported chart style.")
    if table.empty or table[metric].isna().all():
        raise ValueError("No defined measurements for this chart.")

    fig = go.Figure()
    suffix = "%" if metric == "Margin (%)" else ""
    title = metric + (" by " + str(group) if group else "")
    values = [None if pd.isna(v) else float(v) for v in table[metric]]
    labels = [escape(str(v)) if pd.notna(v) else "(missing)"
              for v in table.get("Group", [])]
    height = 360
    if style == "KPI":
        fig.add_indicator(value=values[0], mode="number",
                          number=dict(valueformat=",.2f", suffix=suffix, font_color="#10786c"),
                          title={"text": labels[0] if labels else "Overall"})
        height = 280
    elif style == "Line":
        ordered = sorted(zip(labels, values))
        fig.add_scatter(x=[k for k, _ in ordered], y=[v for _, v in ordered],
                        mode="lines+markers", line=dict(color="#08796c", width=3),
                        marker_size=9, connectgaps=False,
                        hovertemplate="%{x|%d %b %Y}<br>%{y:,.2f}" + suffix + "<extra></extra>")
        ticks = [ordered[round(i * (len(ordered)-1) / min(5, len(ordered)-1))][0]
                 for i in range(min(6, len(ordered)))]
        fig.update_xaxes(type="date", tickformat="%d %b %Y", tickmode="array", tickvals=ticks)
        fig.update_yaxes(ticksuffix=suffix, rangemode="tozero")
    else:
        height = max(315, 130 + len(labels) * 34)
        ids = list(range(len(labels)))
        common = dict(x=values, y=ids, customdata=labels,
                      hovertemplate="%{customdata}<br>%{x:,.2f}" + suffix + "<extra></extra>")
        colors = ["#b84f37" if x is not None and x < 0 else "#08796c" for x in values]
        if style == "Bars":
            fig.add_bar(**common, orientation="h", marker_color=colors)
        else:
            fig.add_scatter(**common, mode="markers", marker=dict(color=colors, size=13))
        fig.update_yaxes(tickmode="array", tickvals=ids, ticktext=labels,
                         autorange="reversed", automargin=True, showgrid=False)
        fig.update_xaxes(ticksuffix=suffix, rangemode="tozero")
    fig.update_layout(
        title=dict(text=escape(title) + "<br><sup>" + escape(scope) + "</sup>", x=.035),
        template="plotly_white", height=height, bargap=.35,
        margin=dict(l=35, r=40, t=98, b=65),
        font=dict(family="Arial", size=13, color="#193749"),
        showlegend=False,
    )
    return fig


def chart_html(fig):
    return fig.to_html(full_html=True, include_plotlyjs=True,
                       config={"displaylogo": False, "responsive": True})


def render_chart(table, metric, group, scope, key, filters=None):
    import streamlit as st

    if table.empty or table[metric].isna().all():
        st.info("No defined values to plot.")
        return
    options = chart_options(table, metric)
    style = options[0]
    if len(options) > 1:
        first, second = st.columns(2)
        choice = first.selectbox("Chart style", ["Automatic", *options], key=key+"_style")
        style = choice if choice != "Automatic" else options[0]
        signature = (tuple(options), metric, group, len(table), scope)
        if second.button("Suggest chart with Ollama", key=key+"_ai"):
            try:
                recommended = suggest_style(options, metric, len(table))
                st.session_state[key+"_tip"] = (signature, recommended)
            except ModelError as error:
                st.session_state.pop(key+"_tip", None)
                st.warning(str(error))
        tip = st.session_state.get(key+"_tip")
        if tip and tip[0] == signature:
            st.caption(f"Ollama suggests {tip[1]}. Manual choices take priority.")
            if choice == "Automatic":
                style = tip[1]

    original_scope = scope
    view = table
    if len(table) > 30 and style != "Line":
        page = st.number_input("Chart page", 1, (len(table)+29)//30, key=key+"_page")
        view = table.iloc[(page-1)*30:page*30]
        scope += f" · Page {page} of {(len(table)+29)//30}"
        st.caption("The chart and HTML export cover the selected page. JSON includes all groups.")
    if view[metric].isna().all():
        st.info("No defined values on this page.")
        return
    fig = make_chart(view, metric, group, style, scope)
    st.plotly_chart(fig, width="stretch", theme=None, key=key+"_plot",
                    config={"displaylogo": False, "toImageButtonOptions": {"format": "png"}})
    st.caption("Hover for values. Use the camera icon for PNG. Missing measures appear as gaps.")
    with st.expander("Export chart"):
        st.caption("Exports contain the displayed group labels. Review before sharing.")
        if st.checkbox("Prepare offline HTML", key=key+"_offline"):
            html = chart_html(fig)
            if filters:
                note = escape(filters["field"] + " = " + ", ".join(filters["values"]))
                html = html.replace("</body>", "<p>Filter: " + note + "</p></body>")
            st.download_button("Download chart (HTML)", html,
                               key+".html", "text/html", key=key+"_html")
        payload = {"scope": original_scope, "filter": filters, "metric": metric,
                   "group_by": group, "style": style,
                   "values": table.astype(object).where(table.notna(), None).to_dict("records")}
        st.download_button("Download chart data (JSON)",
                           json.dumps(payload, allow_nan=False, indent=2),
                           key+".json", "application/json", key=key+"_json")


def render_dashboard(data, mapping, source, metadata):
    import streamlit as st
    from core.business import calculate_kpis
    from core.query_planner import choices_for, execute
    from core.verification import verify

    st.divider()
    st.header("Business dashboard")
    if not st.toggle("Open dashboard", key="open_business_dashboard"):
        return
    st.caption("These filters affect only this dashboard. Ask AnalystAI uses its own full table.")
    _, groups = choices_for(data, mapping, {})
    base = "dash_" + str(st.session_state.get("business_version", 0))
    field = st.selectbox("Filter column", [None, *groups],
                         format_func=lambda c: "All rows" if c is None else c, key=base+"_filter")
    view = data
    filters = None
    scope = source
    if field is not None:
        labels = data[field].astype("string")
        selected = st.multiselect("Include values", labels.dropna().unique().tolist(),
                                  key=base+"_values_"+field)
        if selected:
            view = data.loc[labels.isin(selected)]
            filters = {"field": field, "values": selected}
            description = ", ".join(selected)
            if len(description) > 40:
                description = f"{len(selected)} selected"
            scope += f" · {field} = {description}"
        else:
            st.caption("No values selected. All rows are included.")
    if view.empty:
        st.info("No rows match the filter.")
        return
    scope += f" · {len(view):,} rows"
    st.caption(scope)
    metrics, issues = calculate_kpis(view, mapping)
    for issue in issues:
        st.warning(issue)
    if not metrics:
        st.info("Select at least one valid business field above.")
        return

    cards = st.columns(3)
    for i, label in enumerate(list(metrics)[:3]):
        cards[i].metric(label, f"{metrics[label]:,.2f}" if label not in ("Orders", "Customers")
                        else f"{metrics[label]:,}")
    measures, group_fields = choices_for(view, mapping, metrics)
    left, right = st.columns(2)
    metric = left.selectbox("Dashboard metric", measures,
                            index=measures.index("Total sales") if "Total sales" in measures else 0,
                            key=base+"_measure")
    dimension = right.selectbox("Group dashboard by", [None, *group_fields],
                                format_func=lambda c: "Overall" if c is None else c,
                                key=base+"_group")
    plan = {"action": "breakdown" if dimension else "overall",
            "metric": metric, "group_by": dimension or ""}
    try:
        answer = execute(view, mapping, metrics, plan)
        audit = verify(view, mapping, metrics, plan, (), answer)
    except (ValueError, TypeError, ArithmeticError, duckdb.Error) as error:
        st.warning(str(error))
        return
    if audit["status"] != "Verified":
        st.warning("Chart withheld. " + " ".join(audit["issues"]))
        return
    st.caption("Chart values checked with Python and DuckDB. Summary cards use Python.")
    render_chart(answer[0], metric, dimension, scope, base, filters)
    with st.expander("Dashboard values"):
        st.dataframe(answer[0], hide_index=True, width="stretch")
