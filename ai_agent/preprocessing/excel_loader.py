from pathlib import Path
import pandas as pd

class ExcelDataLoader:
    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)

        if not self.file_path.exists():
            raise FileNotFoundError(
                f"Excel dataset not found: {self.file_path}"
            )

    def get_sheet_names(self) -> list[str]:
        """Return all sheet names in the Excel workbook."""
        excel_file = pd.ExcelFile(self.file_path)
        return excel_file.sheet_names

    def load_sheet(self, sheet_name: str) -> pd.DataFrame:
        """Load a single Excel sheet."""
        return pd.read_excel(
            self.file_path,
            sheet_name=sheet_name
        )

    def load_all_sheets(self) -> dict[str, pd.DataFrame]:
        """Load every sheet from the workbook."""
        excel_file = pd.ExcelFile(self.file_path)

        return {
            sheet_name: pd.read_excel(
                self.file_path,
                sheet_name=sheet_name
            )
            for sheet_name in excel_file.sheet_names
        }

    def inspect(self) -> None:
        """Print basic information about the workbook."""
        sheets = self.load_all_sheets()

        print("\n========================================")
        print("SMARTTRIP AI DATASET")
        print("========================================")

        print(f"\nFile: {self.file_path}")
        print(f"Sheets: {len(sheets)}")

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