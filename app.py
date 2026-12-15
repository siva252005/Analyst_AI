
import streamlit as st

from core.data_loader import (
    load_dataset,
    validate_file,
    get_excel_sheets
)


# Page configuration
st.set_page_config(
    page_title="AnalystAI",
    page_icon="📊",
    layout="wide"
)


# Sidebar
with st.sidebar:

    st.title("📊 AnalystAI")

    st.caption("Self-Verifying AI Data Analyst")

    st.divider()

    st.subheader("Development Status")

    st.success("Phase 1: Project Setup")

    st.info("Phase 2: Data Ingestion")

    st.divider()

    st.write("Supported File Formats")

    st.write("• CSV")
    st.write("• XLSX")

    st.caption("Maximum file size: 50 MB")


# Main interface
st.title("📊 AnalystAI")

st.subheader(
    "Self-Verifying AI Data Analyst Agent"
)

st.write(
    "Upload a structured dataset to begin "
    "the automated analytics workflow."
)


# File upload
uploaded_file = st.file_uploader(
    "Upload your dataset",
    type=["csv", "xlsx"]
)


if uploaded_file is not None:

    try:

        extension = validate_file(
            uploaded_file
        )

        selected_sheet = None

        # Excel worksheet selection
        if extension == ".xlsx":

            sheets = get_excel_sheets(
                uploaded_file
            )

            selected_sheet = st.selectbox(
                "Select an Excel worksheet",
                sheets
            )

        # Load dataset
        df, metadata = load_dataset(
            uploaded_file,
            sheet_name=selected_sheet
        )

        st.success(
            "Dataset loaded successfully!"
        )

        # Dataset overview
        st.header("Dataset Overview")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Rows",
            f"{metadata['total_rows']:,}"
        )

        col2.metric(
            "Total Columns",
            metadata["total_columns"]
        )

        col3.metric(
            "Missing Values",
            metadata["missing_values"]
        )

        col4.metric(
            "File Size",
            f"{metadata['file_size_mb']} MB"
        )

        # Dataset preview
        st.header("Dataset Preview")

        preview_rows = st.selectbox(
            "Number of rows to display",
            [5, 10, 20, 50, 100],
            index=1
        )

        st.dataframe(
            df.head(preview_rows),
            use_container_width=True
        )

        # Column information
        st.header("Column Information")

        column_info = (
            df.dtypes.astype(str)
            .reset_index()
        )

        column_info.columns = [
            "Column",
            "Data Type"
        ]

        st.dataframe(
            column_info,
            use_container_width=True
        )

        # File metadata
        st.header("Dataset Metadata")

        with st.expander(
            "View complete file metadata"
        ):

            st.json(metadata)

        # File integrity
        st.header("Data Integrity")

        st.write(
            "SHA-256 Dataset Fingerprint"
        )

        st.code(
            metadata["file_hash"],
            language="text"
        )

        st.caption(
            "This fingerprint identifies the "
            "original uploaded file and supports "
            "future evidence tracking."
        )

    except Exception as error:

        st.error(
            f"Unable to process dataset: {error}"
        )


else:

    st.info(
        "Upload a CSV or Excel file to begin."
    )
