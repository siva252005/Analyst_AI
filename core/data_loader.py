
import pandas as pd
import hashlib
import io
from pathlib import Path


# Maximum supported file size
MAX_FILE_SIZE_MB = 50


def validate_file(uploaded_file):
    """
    Validate the uploaded file format and size.
    """

    extension = Path(
        uploaded_file.name
    ).suffix.lower()

    if extension not in [".csv", ".xlsx"]:
        raise ValueError(
            "Only CSV and XLSX files are supported."
        )

    file_size = uploaded_file.size

    if file_size == 0:
        raise ValueError("The uploaded file is empty.")

    if file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise ValueError(
            f"File size exceeds {MAX_FILE_SIZE_MB} MB."
        )

    return extension


def generate_file_hash(uploaded_file):
    """
    Generate a SHA-256 fingerprint for the file.
    """

    file_bytes = uploaded_file.getvalue()

    return hashlib.sha256(
        file_bytes
    ).hexdigest()


def get_excel_sheets(uploaded_file):
    """
    Return all worksheet names from an Excel file.
    """

    file_bytes = uploaded_file.getvalue()

    with pd.ExcelFile(
        io.BytesIO(file_bytes),
        engine="openpyxl"
    ) as excel_file:

        return excel_file.sheet_names


def read_csv_file(uploaded_file):
    """
    Read CSV using alternative encodings.
    """

    encodings = [
        "utf-8-sig",
        "utf-8",
        "cp1252",
        "latin-1"
    ]

    file_bytes = uploaded_file.getvalue()

    for encoding in encodings:

        try:

            df = pd.read_csv(
                io.BytesIO(file_bytes),
                encoding=encoding
            )

            return df, encoding

        except UnicodeDecodeError:

            continue

    raise ValueError(
        "Unable to decode the CSV file."
    )


def load_dataset(uploaded_file, sheet_name=None):
    """
    Load and validate a CSV or Excel dataset.
    """

    extension = validate_file(uploaded_file)

    encoding = None

    if extension == ".csv":

        df, encoding = read_csv_file(
            uploaded_file
        )

    elif extension == ".xlsx":

        file_bytes = uploaded_file.getvalue()

        df = pd.read_excel(
            io.BytesIO(file_bytes),
            sheet_name=(
                sheet_name
                if sheet_name is not None
                else 0
            ),
            engine="openpyxl"
        )

    if df.empty:
        raise ValueError(
            "The dataset contains no data rows."
        )

    metadata = {
        "file_name": uploaded_file.name,
        "file_type": extension,
        "file_size_mb": round(
            uploaded_file.size / (1024 * 1024),
            4
        ),
        "total_rows": df.shape[0],
        "total_columns": df.shape[1],
        "missing_values": int(
            df.isnull().sum().sum()
        ),
        "encoding": encoding,
        "sheet_name": sheet_name,
        "file_hash": generate_file_hash(
            uploaded_file
        )
    }

    return df, metadata
