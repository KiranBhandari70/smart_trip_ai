# Entry-point script that runs the main data preprocessing pipeline for Smart Trip AI.
# It reads all sheets from the raw Excel workbook, cleans each table, and saves CSV files to the processed folder.

from pathlib import Path

from preprocessing.excel_loader import ExcelDataLoader
from preprocessing.data_cleaner import SmartTripDataCleaner


# Find the ai_agent directory so relative dataset paths work from any working directory.
BASE_DIR = Path(__file__).resolve().parent

# Point to the master Excel file containing raw districts, destinations, attractions, food, and activities.
DATASET_PATH = (
    BASE_DIR
    / "data"
    / "raw"
    / "SmartTripDataCollection.xlsx"
)

# Point to the output directory where cleaned CSV files will be stored.
PROCESSED_DIR = (
    BASE_DIR
    / "data"
    / "processed"
)


# Runs the end-to-end Excel loading and cleaning workflow; takes no arguments and returns nothing.
def main():

    # Print a startup header to show that preprocessing has begun.
    print("\n========================================")
    print("SMARTTRIP AI - DATA PREPROCESSING")
    print("========================================")


    # Create the Excel loader and read every worksheet into a dictionary of DataFrames.
    loader = ExcelDataLoader(DATASET_PATH)

    sheets = loader.load_all_sheets()

    print(f"\nLoaded {len(sheets)} sheets.")


    # Initialize the data cleaner with the target processed folder and clean all loaded sheets.
    cleaner = SmartTripDataCleaner(
        PROCESSED_DIR
    )

    cleaned = cleaner.process(sheets)


    # Print a summary table showing how many rows and columns were saved for each dataset.
    print("\n========================================")
    print("PREPROCESSING COMPLETE")
    print("========================================")

    for name, dataframe in cleaned.items():

        print(
            f"{name:22} "
            f"{len(dataframe):4} rows | "
            f"{len(dataframe.columns):2} columns"
        )

    # Display the final folder location where all processed CSV files were written.
    print(
        f"\nProcessed files saved to:\n"
        f"{PROCESSED_DIR}"
    )


# Run the main preprocessing function when this script is executed directly from the terminal.
if __name__ == "__main__":
    main()
