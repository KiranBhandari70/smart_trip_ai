from pathlib import Path

from preprocessing.excel_loader import ExcelDataLoader
from preprocessing.data_cleaner import SmartTripDataCleaner


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = (
    BASE_DIR
    / "data"
    / "raw"
    / "SmartTripDataCollection.xlsx"
)

PROCESSED_DIR = (
    BASE_DIR
    / "data"
    / "processed"
)


def main():

    print("\n========================================")
    print("SMARTTRIP AI - DATA PREPROCESSING")
    print("========================================")

    # -------------------------------------
    # Load Excel
    # -------------------------------------

    loader = ExcelDataLoader(DATASET_PATH)

    sheets = loader.load_all_sheets()

    print(f"\nLoaded {len(sheets)} sheets.")

    # -------------------------------------
    # Clean + normalize
    # -------------------------------------

    cleaner = SmartTripDataCleaner(
        PROCESSED_DIR
    )

    cleaned = cleaner.process(sheets)

    # -------------------------------------
    # Summary
    # -------------------------------------

    print("\n========================================")
    print("PREPROCESSING COMPLETE")
    print("========================================")

    for name, dataframe in cleaned.items():

        print(
            f"{name:22} "
            f"{len(dataframe):4} rows | "
            f"{len(dataframe.columns):2} columns"
        )

    print(
        f"\nProcessed files saved to:\n"
        f"{PROCESSED_DIR}"
    )


if __name__ == "__main__":
    main()