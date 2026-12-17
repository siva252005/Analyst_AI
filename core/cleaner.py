"""Phase 4 — review edits on a copy before approving them."""

import math

import numpy as np
import pandas as pd
import streamlit as st

from core.cleaning_report import make_report, render_report


def clean_copy(df, remove_duplicates, drop, rules):
    """Apply only selected actions. Never write to the input or to disk."""

    # Prepare a separate working copy
    work = df.copy(deep=True)

    if remove_duplicates:
        work = work.drop_duplicates().copy()

    # Validate column removal
    if len(drop) >= len(work.columns):
        raise ValueError("Keep at least one column.")
    work = work.drop(columns=drop)

    # Record the selected operations
    log = []

    if remove_duplicates:
        log.append(
            f"Removed {len(df) - len(work)} extra copies of original rows."
        )
    for name in drop:
        log.append(f"Dropped column {name} across {len(work)} rows.")

    # Apply edits in selection order
    for name, trim, convert, fill, custom, outlier in rules:
        s = work[name].copy()

        # Clean whitespace
        if trim:

            def strip_text(v):
                if isinstance(v, str):
                    return v.strip() or pd.NA
                return v

            trimmed = sum(
                isinstance(v, str) and (v != v.strip() or not v) for v in s
            )
            s = s.map(strip_text)
            log.append(
                f"{name} — trimmed text or cleared blanks in {trimmed} cells."
            )

        # Convert data types
        if convert == "Numeric":
            s = pd.to_numeric(s, errors="raise")
        elif convert == "Date (YYYY-MM-DD)":
            s = pd.to_datetime(s, format="%Y-%m-%d", errors="raise")
        if convert != "Keep":
            log.append(
                f"{name} — converted {int(s.count())} values to {convert}."
            )

        # Check numeric input
        numeric = pd.api.types.is_numeric_dtype(
            s
        ) and not pd.api.types.is_bool_dtype(s)
        if numeric and (outlier != "Keep" or fill != "Keep"):
            if any(abs(v) > 2**53 for v in s.dropna() if math.isfinite(v)):
                raise ValueError(
                    f"{name} contains large numbers. Keep this column unchanged."
                )
            s = s.astype(float)
            if np.isinf(s).any():
                raise ValueError(
                    f"{name} contains infinity. Review it before numeric edits."
                )

        # Review extreme values using the IQR limits
        if outlier != "Keep":
            x = s.dropna()
            if len(x) < 4:
                raise ValueError(
                    f"{name} needs four numbers for the outlier check."
                )
            q1, q3 = x.quantile([0.25, 0.75])
            span = 1.5 * (q3 - q1)
            low, high = q1 - span, q3 + span
            mask = (s < low) | (s > high)
            if outlier == "Cap":
                s = s.clip(low, high)
            else:
                s = s[~mask]
                work = work.loc[s.index].copy()
            log.append(
                f"{name} — {outlier} applied to {int(mask.sum())} rows, limits {low:g} to {high:g}."
            )

        # Fill missing values
        if fill != "Keep" and s.isna().any():
            count = int(s.isna().sum())
            if fill == "Mode":
                modes = s.mode()
                if len(modes) != 1:
                    raise ValueError(
                        f"{name} has no single mode. Choose a custom value or Keep."
                    )
                value = modes.iloc[0]
            elif fill in ("Mean", "Median"):
                value = s.mean() if fill == "Mean" else s.median()
            else:
                value = float(custom) if numeric else custom.strip()
                if not numeric and not value:
                    raise ValueError(f"Enter a replacement for {name}.")
            if numeric and not math.isfinite(value):
                raise ValueError(f"Choose a finite replacement for {name}.")
            s = s.fillna(value)
            log.append(
                f"{name} — filled {count} missing cells using {fill} ({value})."
            )

        # Save this column in the copy
        work[name] = s

    # Check the final table
    if work.empty:
        raise ValueError("This plan removes all rows. Change the selection.")

    return work, log


def render_cleaning(df, metadata):
    st.header("Review and approve cleaning")

    # Track the uploaded file and worksheet
    source = (metadata["file_hash"], metadata.get("sheet_name"))
    state = st.session_state
    if state.get("clean_source") != source:
        state.clean_source = source
        state.clean_version = state.get("clean_version", 0) + 1
        state.pop("approved_cleaning", None)
        state.clean_history = []

    # Reset controls and approvals
    key = f"clean_{state.clean_version}_"
    if st.button("Reset cleaning", key=key + "reset"):
        state.pop("approved_cleaning", None)
        state.clean_history = []
        state.clean_version += 1
        st.rerun()

    # Choose rows and columns
    dedup = st.checkbox("Remove exact duplicate rows", key=key + "dup")
    drop = st.multiselect("Columns to remove", list(df.columns), key=key + "drop")
    chosen = st.multiselect(
        "Columns to edit", [c for c in df if c not in drop], key=key + "edit"
    )
    st.caption(
        "The preview removes duplicates first, then drops columns and applies edits "
        "in selection order. Outlier limits use the remaining rows."
    )

    # Show controls for each selected column
    rules = []

    for col in chosen:
        k = key + str(df.columns.get_loc(col))
        s = df[col]

        with st.container(border=True):
            st.subheader(f"Edit {col}")

            text = pd.api.types.is_string_dtype(
                s.dtype
            ) or pd.api.types.is_object_dtype(s.dtype)

            trim = text and st.checkbox(
                "Trim spaces and treat blank text as missing", key=k + "trim"
            )

            convert = (
                st.selectbox(
                    "Convert to",
                    ["Keep", "Numeric", "Date (YYYY-MM-DD)"],
                    key=k + "type",
                )
                if text
                else "Keep"
            )

            numeric = convert == "Numeric" or (
                pd.api.types.is_numeric_dtype(s)
                and not pd.api.types.is_bool_dtype(s)
            )

            action = (
                st.selectbox(
                    "Potential outliers",
                    ["Keep", "Cap", "Remove rows"],
                    key=k + "out",
                )
                if numeric
                else "Keep"
            )

            options = ["Keep", "Mode"]
            if numeric:
                options += ["Mean", "Median", "Custom"]
            elif text and convert == "Keep":
                options += ["Custom"]

            fill = st.selectbox(
                "Missing values", options, key=k + "fill" + convert
            )

            custom = (
                st.text_input("Replacement value", key=k + "value")
                if fill == "Custom"
                else ""
            )

            rules.append((col, trim, convert, fill, custom, action))

    # Clear any approval for an older selection
    plan = (dedup, drop, rules)
    saved = state.get("approved_cleaning")
    if saved and saved["plan"] != plan:
        state.pop("approved_cleaning", None)
        st.info("Selections changed. Review and approve the new preview.")
    if not (dedup or drop or chosen):
        st.info(
            "Choose a cleaning action to preview it. The original stays unchanged."
        )
        return None

    # Build the preview
    try:
        candidate, log = clean_copy(df, *plan)
    except (ValueError, TypeError, OverflowError) as error:
        st.error(f"Preview unavailable. {error}")
        return None

    # Display the proposed result
    st.subheader("Cleaning preview")
    for line in log:
        st.write(line)
    st.write(
        f"{len(candidate)} rows · {len(candidate.columns)} columns · {int(candidate.isna().sum().sum())} missing cells"
    )
    st.dataframe(candidate, width="stretch")

    # Approve the current copy
    if candidate.equals(df):
        st.info("No changes to approve.")
        return None

    if not state.get("approved_cleaning") and st.button(
        "Approve and apply to a copy", type="primary", key=key + "apply"
    ):
        history = state.setdefault("clean_history", [])
        report = make_report(df, candidate, metadata, log)
        report["approval"] = len(history) + 1
        history.append(report)
        state.approved_cleaning = dict(
            report=report,
            source=source,
            plan=plan,
            data=candidate.copy(),
            actions=log,
        )

    if state.get("approved_cleaning") and "report" not in state.approved_cleaning:
        state.pop("approved_cleaning")
        st.rerun()

    if state.get("approved_cleaning"):
        st.success(
            "Cleaned copy approved for this session. The original profile above stays unchanged."
        )
        render_report(state.approved_cleaning, state.clean_history)
        return state.approved_cleaning["data"]
    return None
