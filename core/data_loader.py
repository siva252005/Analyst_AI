
import pandas as pd


def load_dataset(uploaded_file):
    """
    Load a CSV or Excel file into a Pandas DataFrame.
    """

    file_name = uploaded_file.name.lower()

    if file_name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)

    elif file_name.endswith(".xlsx"):
        df = pd.read_excel(
            uploaded_file,
            engine="openpyxl"
        )

    else:
        raise ValueError("Unsupported file format.")

    return df
