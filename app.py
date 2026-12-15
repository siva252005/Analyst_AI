
import streamlit as st

from core.data_loader import load_dataset


# Page configuration
st.set_page_config(
    page_title="AnalystAI",
    page_icon="📊",
    layout="wide"
)

# Project title
st.title("📊 AnalystAI")

st.subheader(
    "Self-Verifying AI Data Analyst Agent"
)

st.write(
    "Upload your dataset to begin the "
    "automated data analytics workflow."
)

# File upload
uploaded_file = st.file_uploader(
    "Upload your dataset",
    type=["csv", "xlsx"]
)

if uploaded_file is not None:

    try:

        # Load dataset
        df = load_dataset(uploaded_file)

        st.success("Dataset loaded successfully!")

        # Dataset overview
        st.header("Dataset Overview")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Rows",
            df.shape[0]
        )

        col2.metric(
            "Total Columns",
            df.shape[1]
        )

        col3.metric(
            "Missing Values",
            int(df.isnull().sum().sum())
        )

        # Dataset preview
        st.header("Dataset Preview")

        st.dataframe(
            df.head(10)
        )

        # Column names
        st.header("Dataset Columns")

        st.write(
            df.columns.tolist()
        )

        # Data types
        st.header("Column Data Types")

        st.dataframe(
            df.dtypes.astype(str)
            .reset_index()
            .rename(
                columns={
                    "index": "Column",
                    0: "Data Type"
                }
            )
        )

    except Exception as error:

        st.error(
            f"Unable to load dataset: {error}"
        )

else:

    st.info(
        "Please upload a CSV or Excel file."
    )
