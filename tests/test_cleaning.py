"""Regression checks for the Phase 4 cleaning workflow."""

import json
import unittest
from pathlib import Path
from io import BytesIO

import pandas as pd
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

from core.cleaner import clean_copy
from core.cleaning_report import make_report, csv_bytes, excel_bytes

SALES = Path(__file__).parent / "fixtures" / "sales.csv"


class CleaningTests(unittest.TestCase):
    def setUp(self):
        self.df = pd.read_csv(SALES)
        self.cleaned, self.log = clean_copy(
            self.df,
            True,
            ["Notes"],
            [("City", True, "Keep", "Custom", "Unknown", "Keep")],
        )

    def test_original_and_copy(self):
        pd.testing.assert_frame_equal(self.df, pd.read_csv(SALES))
        self.assertEqual(self.cleaned.shape, (7, 4))
        self.assertEqual(self.cleaned["Sales"].sum(), 710)
        self.assertEqual(self.cleaned["City"].iloc[2], "Unknown")

    def test_report(self):
        report = make_report(
            self.df, self.cleaned, {"file_hash": "example"}, self.log
        )
        result = json.loads(json.dumps(report, allow_nan=False))
        self.assertEqual(result["before"]["Quality score"], 80.5)
        self.assertEqual(result["after"]["Quality score"], 100)
        self.assertEqual(result["after"]["Flagged numeric cells"], 1)
        self.assertEqual(result["score_change_points"], 19.5)
        self.assertEqual(result["relative_change_pct"], 24.22)
        self.assertTrue(result["approved_utc"])
        self.assertEqual(len(result["actions"]), 4)

    def test_csv_and_excel(self):
        for reader, export in [
            (pd.read_csv, csv_bytes),
            (pd.read_excel, excel_bytes),
        ]:
            actual = reader(BytesIO(export(self.cleaned)))
            pd.testing.assert_frame_equal(
                actual, self.cleaned.reset_index(drop=True)
            )

    def test_spreadsheet_text(self):
        frame = pd.DataFrame({"Label": ["=1+2"], "Amount": [-5]})
        self.assertIn("'=1+2,-5", csv_bytes(frame).decode("utf-8-sig"))
        sheet = load_workbook(BytesIO(excel_bytes(frame))).active
        self.assertEqual(sheet["A2"].data_type, "s")
        self.assertEqual(sheet["B2"].value, -5)

    def test_outlier_choices(self):
        for action, maximum in [("Cap", 90), ("Remove rows", 60)]:
            cleaned, _ = clean_copy(
                self.df, False, [], [("Sales", False, "Keep", "Keep", "", action)]
            )
            self.assertEqual(cleaned.Sales.max(), maximum)

    def test_approval_history_and_reset(self):
        app = AppTest.from_string(f"""
import pandas as pd
from core.cleaner import render_cleaning
render_cleaning(pd.read_csv({str(SALES.resolve())!r}), {{"file_hash": "sample"}})
""").run(timeout=20)
        app.checkbox[0].check()
        app.multiselect[0].select("Notes")
        app.multiselect[1].select("City").run()
        app.selectbox[-1].select("Custom").run()
        app.text_input[0].input("Unknown").run()
        self.assertFalse(app.get("download_button"))
        app.button[-1].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.get("download_button")), 3)
        self.assertEqual(
            app.session_state["clean_history"][0]["after"]["Rows"], 7
        )
        app.run()
        self.assertEqual(len(app.session_state["clean_history"]), 1)
        app.text_input[0].input("Unspecified").run()
        self.assertFalse(app.get("download_button"))
        self.assertNotIn("approved_cleaning", app.session_state)
        app.button[-1].click().run()
        self.assertEqual(len(app.session_state["clean_history"]), 2)
        app.button[0].click().run()
        self.assertEqual(app.session_state["clean_history"], [])
        self.assertNotIn("approved_cleaning", app.session_state)
