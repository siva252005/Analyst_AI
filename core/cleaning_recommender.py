import pandas as pd
import streamlit as st

from core.profiler import build_profile


# ==========================================
# CLEANING RECOMMENDATION ENGINE
# ==========================================

def generate_recommendations(df):

    profile = build_profile(df)

    recommendations = []

    # Duplicate records
    duplicates = profile["summary"]["duplicate_rows"]

    if duplicates > 0:

        recommendations.append({
            "Column": "Entire Dataset",
            "Issue": "Duplicate Records",
            "Affected": duplicates,
            "Severity": "High",
            "Recommendation": (
                "Review and remove duplicate records"
            )
        })

    # Column-level recommendations
    for column, (_, series) in zip(
        profile["columns"],
        df.items()
    ):

        name = column["Column"]
        kind = column["Type"]
        missing = column["Missing"]
        missing_pct = column["Missing %"]
        constant = column["Constant"]

        # Completely empty columns
        if kind == "Empty":

            recommendations.append({
                "Column": name,
                "Issue": "Empty Column",
                "Affected": len(df),
                "Severity": "High",
                "Recommendation": (
                    "Consider removing the empty column"
                )
            })

            continue

        # Missing values
        if missing > 0:

            if missing_pct >= 50:

                severity = "High"

                action = (
                    "Review column usefulness before "
                    "imputation or removal"
                )

            elif kind == "Numeric":

                severity = (
                    "Medium"
                    if missing_pct >= 10
                    else "Low"
                )

                action = (
                    "Consider median imputation "
                    "after reviewing the distribution"
                )

            elif kind == "Categorical / text":

                severity = (
                    "Medium"
                    if missing_pct >= 10
                    else "Low"
                )

                action = (
                    "Consider mode or Unknown replacement"
                )

            elif kind == "Datetime":

                severity = "Medium"

                action = (
                    "Review missing dates manually"
                )

            else:

                severity = "Medium"

                action = (
                    "Review missing values manually"
                )

            recommendations.append({
                "Column": name,
                "Issue": "Missing Values",
                "Affected": missing,
                "Severity": severity,
                "Recommendation": action
            })

        # Constant columns
        if constant:

            recommendations.append({
                "Column": name,
                "Issue": "Constant Column",
                "Affected": int(series.notna().sum()),
                "Severity": "Low",
                "Recommendation": (
                    "Review whether the column "
                    "provides useful business context"
                )
            })

        # Unnecessary whitespace
        if kind == "Categorical / text":

            whitespace_count = int(
                series.dropna().map(
                    lambda value: (
                        isinstance(value, str)
                        and value != value.strip()
                    )
                ).sum()
            )

            if whitespace_count > 0:

                recommendations.append({
                    "Column": name,
                    "Issue": "Extra Whitespace",
                    "Affected": whitespace_count,
                    "Severity": "Low",
                    "Recommendation": (
                        "Remove leading and trailing spaces"
                    )
                })

            # Whitespace-only cells
            blank_count = int(
                series.dropna().map(
                    lambda value: (
                        isinstance(value, str)
                        and not value.strip()
                    )
                ).sum()
            )

            if blank_count > 0:

                recommendations.append({
                    "Column": name,
                    "Issue": "Blank Text",
                    "Affected": blank_count,
                    "Severity": "Medium",
                    "Recommendation": (
                        "Convert blank text into missing values"
                    )
                })

    # Numerical outliers
    for numeric in profile["numeric"]:

        outliers = numeric.get("Outliers")

        if outliers is not None and outliers > 0:

            recommendations.append({
                "Column": numeric["Column"],
                "Issue": "Potential Outliers",
                "Affected": outliers,
                "Severity": "Medium",
                "Recommendation": (
                    "Investigate extreme values "
                    "before modification"
                )
            })

        infinite = numeric.get("Infinite", 0)

        if infinite > 0:

            recommendations.append({
                "Column": numeric["Column"],
                "Issue": "Infinite Values",
                "Affected": infinite,
                "Severity": "High",
                "Recommendation": (
                    "Review and replace invalid "
                    "infinite values"
                )
            })

    # Sort recommendations by severity
    severity_order = {
        "High": 0,
        "Medium": 1,
        "Low": 2
    }

    recommendations.sort(
        key=lambda item: severity_order[
            item["Severity"]
        ]
    )

    return recommendations


# ==========================================
# STREAMLIT RECOMMENDATION INTERFACE
# ==========================================

def render_recommendations(df):

    st.header("🧹 Data Cleaning Recommendations")

    st.caption(
        "Automatically identify data quality issues "
        "and recommend appropriate cleaning actions."
    )

    recommendations = generate_recommendations(df)

    if not recommendations:

        st.success(
            "No issues detected by the current "
            "cleaning recommendation rules."
        )

        return

    recommendation_df = pd.DataFrame(
        recommendations
    )

    total_issues = len(recommendations)

    high_count = int(
        (
            recommendation_df["Severity"] == "High"
        ).sum()
    )

    medium_count = int(
        (
            recommendation_df["Severity"] == "Medium"
        ).sum()
    )

    low_count = int(
        (
            recommendation_df["Severity"] == "Low"
        ).sum()
    )

    # Issue summary
    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Issues",
        total_issues
    )

    col2.metric(
        "🔴 High Priority",
        high_count
    )

    col3.metric(
        "🟠 Medium Priority",
        medium_count
    )

    col4.metric(
        "🟢 Low Priority",
        low_count
    )

    st.divider()

    # Severity filter
    selected_severity = st.selectbox(
        "Filter recommendations by severity",
        ["All", "High", "Medium", "Low"],
        key="cleaning_severity_filter"
    )

    filtered_df = recommendation_df.copy()

    if selected_severity != "All":

        filtered_df = recommendation_df[
            recommendation_df["Severity"]
            == selected_severity
        ]

    # Recommendations table
    st.subheader("Recommended Cleaning Actions")

    st.dataframe(
        filtered_df,
        width="stretch",
        hide_index=True
    )

    # Detailed recommendations
    st.subheader("Detailed Recommendations")

    for index, recommendation in enumerate(
        filtered_df.to_dict("records"),
        start=1
    ):

        severity = recommendation["Severity"]

        if severity == "High":
            icon = "🔴"

        elif severity == "Medium":
            icon = "🟠"

        else:
            icon = "🟢"

        with st.expander(
            f"{icon} {index}. "
            f"{recommendation['Column']} — "
            f"{recommendation['Issue']}"
        ):

            st.write(
                "**Column:**",
                recommendation["Column"]
            )

            st.write(
                "**Issue:**",
                recommendation["Issue"]
            )

            st.write(
                "**Affected rows:**",
                recommendation["Affected"]
            )

            st.write(
                "**Severity:**",
                recommendation["Severity"]
            )

            st.write(
                "**Recommended action:**",
                recommendation["Recommendation"]
            )

    st.info(
        "These are rule-based recommendations. "
        "No changes have been applied "
        "to the original dataset."
    )