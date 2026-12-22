from core.llm_client import render_llm_check
import streamlit as st

from core.data_loader import (
    load_dataset,
    validate_file,
    get_excel_sheets
)

from core.profiler import render_profile
from core.cleaning_recommender import (
    render_recommendations
)
from core.cleaner import render_cleaning
from core.univariate import render_univariate
from core.llm_client import render_llm_check

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AnalystAI",
    page_icon="📊",
    layout="wide"
)


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.title("📊 AnalystAI")

    st.caption("Self-Verifying AI Data Analyst")

    st.divider()

    st.subheader("Development Status")

    st.success("Phase 1: Project Setup")

    st.success("Phase 2: Data Ingestion")

    st.success("Phase 3: Data Profiling")

    st.success("Phase 4: Intelligent Data Cleaning")

    st.success("Phase 5: Exploratory Data Analysis")

    st.success("Phase 6: Business Analytics Engine")

    st.success("Phase 7: LLM Integration")

    st.success("Phase 8: Agent Orchestration")

    st.success("Phase 9: Self-Verification Engine")

    st.success("Phase 10: Visualization and Dashboard")
        
    st.divider()

    render_llm_check()

    st.divider()

    st.subheader("Supported File Formats")

    st.write("• CSV (.csv)")
    st.write("• Excel (.xlsx)")

    st.caption("Maximum file size: 50 MB")

    st.divider()

    st.caption("Developed by Siva S")


# ==========================================
# MAIN INTERFACE
# ==========================================

st.title("📊 AnalystAI")

st.subheader(
    "Self-Verifying AI Data Analyst Agent"
)

st.write(
    "Upload a structured dataset to begin "
    "the automated analytics workflow."
)

st.caption(
    "Calculate • Verify • Explain • "
    "Visualize • Provide Evidence"
)

st.divider()


# ==========================================
# FILE UPLOAD
# ==========================================

uploaded_file = st.file_uploader(
    "Upload your dataset",
    type=["csv", "xlsx"]
)


if uploaded_file is not None:

    try:

        # ==================================
        # PHASE 2 - FILE VALIDATION
        # ==================================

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


        # ==================================
        # DATASET LOADING
        # ==================================

        with st.spinner("Loading dataset..."):

            df, metadata = load_dataset(
                uploaded_file,
                sheet_name=selected_sheet
            )

        st.success(
            "Dataset loaded successfully!"
        )


        # ==================================
        # DATASET OVERVIEW
        # ==================================

        st.header("📋 Dataset Overview")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Rows",
            f"{metadata['total_rows']:,}"
        )

        col2.metric(
            "Total Columns",
            f"{metadata['total_columns']:,}"
        )

        col3.metric(
            "Missing Values",
            f"{metadata['missing_values']:,}"
        )

        col4.metric(
            "File Size",
            f"{metadata['file_size_mb']} MB"
        )

        st.divider()


        # ==================================
        # DATASET PREVIEW
        # ==================================

        st.header("📄 Dataset Preview")

        preview_rows = st.selectbox(
            "Number of rows to display",
            [5, 10, 20, 50, 100],
            index=1
        )

        st.dataframe(
            df.head(preview_rows),
            width="stretch"
        )

        st.caption(
            f"Displaying {min(preview_rows, len(df))} "
            f"of {len(df):,} rows."
        )

        st.divider()


        # ==================================
        # COLUMN INFORMATION
        # ==================================

        st.header("📑 Column Information")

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
            width="stretch",
            hide_index=True
        )

        st.divider()


        # ==================================
        # DATASET METADATA
        # ==================================

        st.header("📂 Dataset Metadata")

        with st.expander(
            "View complete file metadata"
        ):

            st.json(metadata)

        st.divider()


        # ==================================
        # DATA INTEGRITY
        # ==================================

        st.header("🔐 Data Integrity")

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

        st.divider()


        # ==================================
        # PHASE 3 - AUTOMATED DATA PROFILING
        # ==================================

        with st.spinner(
            "Analyzing dataset quality and statistics..."
        ):

            render_profile(
                df,
                metadata
            )

        st.success(
            "Data profiling completed successfully!"
        )

        st.divider()

        # ==================================
        # PHASE 4 - INTELLIGENT DATA CLEANING
        # ==================================

        with st.spinner(
            "Generating cleaning recommendations..."
        ):

            render_recommendations(df)

        st.divider()

        # Cleaning execution

        cleaned_df = render_cleaning(
            df,
            metadata
        )
        # ==================================
        # PHASE 5 - EXPLORATORY DATA ANALYSIS
        # ==================================

        render_univariate(
            df,
            cleaned_df,
            metadata
        )    
    # ======================================
    # ERROR HANDLING
    # ======================================

    except ValueError as error:

        st.error(
            f"Validation Error: {error}"
        )

    except Exception as error:

        st.exception(error)

# ==========================================
# WHEN NO DATASET IS UPLOADED
# ==========================================

else:

    st.info(
        "Upload a CSV or Excel file to begin."
    )

    st.subheader("Available Features")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown(
            """
            #### 📂 Data Ingestion

            - CSV and Excel support
            - File format validation
            - File size validation
            - Multiple Excel worksheets
            - Encoding fallback
            - Dataset metadata
            - SHA-256 fingerprint
            """
        )

    with col2:

        st.markdown(
            """
            #### 🔍 Data Profiling

            - Missing value analysis
            - Duplicate detection
            - Column classification
            - Unique value analysis
            - Descriptive statistics
            - Outlier detection
            - Data quality scoring
            - Downloadable JSON report
            """
        )