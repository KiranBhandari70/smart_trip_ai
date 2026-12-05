# Utility module for reading Smart Trip AI travel datasets from a multi-sheet Excel workbook.
# It checks that the Excel file exists, loads individual or all sheets into pandas DataFrames, and prints previews.

from pathlib import Path
import pandas as pd

# Helper class that wraps pandas Excel reading functions for a given workbook file path.
class ExcelDataLoader:
    # Stores the Excel file path and raises an error immediately if the file is missing on disk.
    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)

        # Verify that the dataset workbook actually exists before trying to read any sheets.
        if not self.file_path.exists():
            raise FileNotFoundError(
                f"Excel dataset not found: {self.file_path}"
            )

    # Opens the workbook metadata and returns a list of all worksheet names inside it.
    def get_sheet_names(self) -> list[str]:
        excel_file = pd.ExcelFile(self.file_path)
        return excel_file.sheet_names

    # Takes a worksheet name and returns that single sheet loaded as a pandas DataFrame.
    def load_sheet(self, sheet_name: str) -> pd.DataFrame:
        return pd.read_excel(
            self.file_path,
            sheet_name=sheet_name
        )

    # Reads every worksheet in the Excel file and returns a dictionary mapping sheet names to DataFrames.
    def load_all_sheets(self) -> dict[str, pd.DataFrame]:
        excel_file = pd.ExcelFile(self.file_path)

        # Loop over all discovered sheet names and load each one into memory.
        return {
            sheet_name: pd.read_excel(
                self.file_path,
                sheet_name=sheet_name
            )
            for sheet_name in excel_file.sheet_names
        }

    # Loads all worksheets and prints row counts, column names, and sample rows to the console for inspection.
    def inspect(self) -> None:
        sheets = self.load_all_sheets()

        print("\n========================================")
        print("SMARTTRIP AI DATASET")
        print("========================================")

        print(f"\nFile: {self.file_path}")
        print(f"Sheets: {len(sheets)}")

        # Print detailed structure information and the first three records for every worksheet.
        for sheet_name, dataframe in sheets.items():
            print("\n----------------------------------------")
            print(f"Sheet: {sheet_name}")
            print("----------------------------------------")

            print(f"Rows: {len(dataframe)}")
            print(f"Columns: {len(dataframe.columns)}")

            print("\nColumns:")
            for column in dataframe.columns:
                print(f"  - {column}")

            print("\nFirst 3 rows:")
            print(dataframe.head(3).to_string(index=False))
