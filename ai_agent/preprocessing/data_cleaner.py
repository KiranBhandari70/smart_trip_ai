# Data cleaning module that standardizes raw Smart Trip AI Excel worksheets into clean CSV datasets.
# It fixes column names, trims messy text, converts coordinates to numbers, and parses cost and duration ranges.

from __future__ import annotations

from pathlib import Path
import re
import pandas as pd


# Main cleaner class that processes districts, destinations, attractions, activities, food, experiences, and seasonality.
class SmartTripDataCleaner:

    # Stores the target output folder and creates it automatically if it does not already exist.
    def __init__(self, output_dir: str | Path):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)


    # Takes a DataFrame, converts column headers to lowercase snake_case, fixes typos, and returns the updated copy.
    @staticmethod
    def clean_column_names(df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        # Strip spaces, lowercase letters, and replace special characters with underscores.
        df.columns = (
            df.columns
            .astype(str)
            .str.strip()
            .str.lower()
            .str.replace(r"[^a-z0-9]+", "_", regex=True)
            .str.strip("_")
        )

        # Correct a known spelling typo in the raw Excel longitude column header.
        if "lomgitude" in df.columns:
            df = df.rename(columns={"lomgitude": "longitude"})

        return df

    # Takes a cell value, collapses extra whitespace, and returns a clean string or None if blank/missing.
    @staticmethod
    def clean_text(value):
        if pd.isna(value):
            return None

        value = str(value)

        # Replace multiple spaces, tabs, or newlines with a single space.
        value = re.sub(r"\s+", " ", value)

        return value.strip()

    # Extracts numbers from a cost string like "500-1000" and returns a dict with min_cost, max_cost, and avg_cost.
    @staticmethod
    def parse_cost_range(value):

        # Return None values when the cost cell is empty.
        if pd.isna(value):
            return {
                "min_cost": None,
                "max_cost": None,
                "avg_cost": None,
            }

        text = str(value).strip()

        # Find all integer or decimal numbers inside the cost text.
        numbers = re.findall(r"\d+(?:\.\d+)?", text)

        if not numbers:
            return {
                "min_cost": None,
                "max_cost": None,
                "avg_cost": None,
            }

        numbers = [float(number) for number in numbers]

        # Handle both single fixed prices and min-to-max price ranges, then compute the midpoint average.
        if len(numbers) == 1:
            minimum = numbers[0]
            maximum = numbers[0]

        else:
            minimum = min(numbers)
            maximum = max(numbers)

        average = (minimum + maximum) / 2

        return {
            "min_cost": minimum,
            "max_cost": maximum,
            "avg_cost": average,
        }

    # Parses visit duration strings like "1-2 hours" or "45 min" and returns the average duration in hours.
    @staticmethod
    def parse_duration(value):

        if pd.isna(value):
            return None

        text = str(value).lower().strip()

        # Normalize different dash symbols before extracting numeric values.
        text = (
            text
            .replace("–", "-")
            .replace("—", "-")
        )

        numbers = re.findall(r"\d+(?:\.\d+)?", text)

        if not numbers:
            return None

        numbers = [float(n) for n in numbers]

        average = sum(numbers) / len(numbers)

        # Convert minutes into hours when the text mentions "min".
        if "min" in text:
            return average / 60

        return average


    # Cleans the Districts sheet by normalizing text fields and converting latitude and longitude to floats.
    def clean_districts(self, df):
        df = self.clean_column_names(df)

        text_columns = [
            "district_id",
            "district_name",
            "province",
            "description",
        ]

        for column in text_columns:
            if column in df.columns:
                df[column] = df[column].apply(self.clean_text)

        # Convert map coordinates to numeric values, turning invalid entries into NaN.
        df["latitude"] = pd.to_numeric(
            df["latitude"],
            errors="coerce"
        )

        df["longitude"] = pd.to_numeric(
            df["longitude"],
            errors="coerce"
        )

        return df

    # Cleans the Destinations sheet, standardizing text descriptions and geographic coordinates.
    def clean_destinations(self, df):
        df = self.clean_column_names(df)

        text_columns = [
            "destination_id",
            "district_id",
            "destination_name",
            "destination_type",
            "description",
            "recommended_days",
        ]

        for column in text_columns:
            if column in df.columns:
                df[column] = df[column].apply(self.clean_text)

        df["latitude"] = pd.to_numeric(
            df["latitude"],
            errors="coerce"
        )

        df["longitude"] = pd.to_numeric(
            df["longitude"],
            errors="coerce"
        )

        return df

    # Cleans the Attractions sheet and computes a numeric visit_duration_hours column from text durations.
    def clean_attractions(self, df):
        df = self.clean_column_names(df)

        text_columns = [
            "attraction_id",
            "destination_id",
            "attraction_name",
            "category",
            "description",
            "best_season",
        ]

        for column in text_columns:
            if column in df.columns:
                df[column] = df[column].apply(self.clean_text)

        df["latitude"] = pd.to_numeric(
            df["latitude"],
            errors="coerce"
        )

        df["longitude"] = pd.to_numeric(
            df["longitude"],
            errors="coerce"
        )

        # Parse human-readable duration strings into decimal hours for daily itinerary scheduling.
        df["visit_duration_hours"] = (
            df["estimated_visit_duration"]
            .apply(self.parse_duration)
        )

        return df

    # Cleans the Activities sheet and splits estimated_cost_npr into min, max, and average NPR cost columns.
    def clean_activities(self, df):
        df = self.clean_column_names(df)

        text_columns = [
            "activity_id",
            "destination_id",
            "activity_name",
            "category",
            "best_season",
        ]

        for column in text_columns:
            if column in df.columns:
                df[column] = df[column].apply(self.clean_text)

        # Parse cost ranges into structured numeric columns for budget calculations.
        costs = df["estimated_cost_npr"].apply(
            self.parse_cost_range
        )

        cost_df = pd.DataFrame(costs.tolist())

        df["min_cost_npr"] = cost_df["min_cost"]
        df["max_cost_npr"] = cost_df["max_cost"]
        df["avg_cost_npr"] = cost_df["avg_cost"]

        return df

    # Cleans the Local Experience sheet and extracts numeric cost ranges and duration in hours.
    def clean_local_experiences(self, df):
        df = self.clean_column_names(df)

        text_columns = [
            "experience_id",
            "destination_id",
            "experience_name",
            "experience_type",
            "description",
            "interaction_level",
            "duration",
        ]

        for column in text_columns:
            if column in df.columns:
                df[column] = df[column].apply(self.clean_text)

        # Expand text cost ranges into min, max, and average NPR columns.
        costs = df["estimated_cost_npr"].apply(
            self.parse_cost_range
        )

        cost_df = pd.DataFrame(costs.tolist())

        df["min_cost_npr"] = cost_df["min_cost"]
        df["max_cost_npr"] = cost_df["max_cost"]
        df["avg_cost_npr"] = cost_df["avg_cost"]

        # Convert experience duration strings into numeric hours.
        df["duration_hours"] = (
            df["duration"]
            .apply(self.parse_duration)
        )

        return df

    # Cleans the Food sheet by trimming text columns and converting average_cost_npr to a numeric column.
    def clean_food(self, df):
        df = self.clean_column_names(df)

        text_columns = [
            "food_id",
            "destination_id",
            "destination_name",
            "food_name",
            "food_type",
            "description",
            "meal_type",
            "experience_type",
        ]

        for column in text_columns:
            if column in df.columns:
                df[column] = df[column].apply(self.clean_text)

        df["average_cost_npr"] = pd.to_numeric(
            df["average_cost_npr"],
            errors="coerce"
        )

        return df

    # Cleans the Seasonality sheet by normalizing weather conditions, tourism levels, and travel notes.
    def clean_seasonality(self, df):
        df = self.clean_column_names(df)

        text_columns = [
            "seasonality_id",
            "destination_id",
            "destination_name",
            "season",
            "conditions",
            "tourism_level",
            "activities_available",
            "major_restrictions",
            "notes",
        ]

        for column in text_columns:
            if column in df.columns:
                df[column] = df[column].apply(self.clean_text)

        return df


    # Saves a cleaned DataFrame to CSV in the output directory using UTF-8-SIG encoding and prints row counts.
    def save(self, df: pd.DataFrame, filename: str):
        path = self.output_dir / filename

        df.to_csv(
            path,
            index=False,
            encoding="utf-8-sig"
        )

        print(f"Saved: {path}")
        print(f"Rows: {len(df)}")
        print(f"Columns: {len(df.columns)}")


    # Takes the dictionary of raw Excel sheets, cleans each available table, saves all CSVs, and returns them.
    def process(self, sheets: dict[str, pd.DataFrame]):

        cleaned = {}

        # Run the dedicated cleaning method for each expected sheet present in the workbook.
        if "Districts" in sheets:
            cleaned["districts"] = self.clean_districts(
                sheets["Districts"]
            )

        if "Destinations" in sheets:
            cleaned["destinations"] = self.clean_destinations(
                sheets["Destinations"]
            )

        if "Attractions" in sheets:
            cleaned["attractions"] = self.clean_attractions(
                sheets["Attractions"]
            )

        if "Activities" in sheets:
            cleaned["activities"] = self.clean_activities(
                sheets["Activities"]
            )

        if "Local Experience" in sheets:
            cleaned["local_experiences"] = (
                self.clean_local_experiences(
                    sheets["Local Experience"]
                )
            )

        if "Food" in sheets:
            cleaned["food"] = self.clean_food(
                sheets["Food"]
            )

        if "Seasonality" in sheets:
            cleaned["seasonality"] = self.clean_seasonality(
                sheets["Seasonality"]
            )

        # Map each internal dataset key to its final output CSV filename and write all files to disk.
        filenames = {
            "districts": "districts.csv",
            "destinations": "destinations.csv",
            "attractions": "attractions.csv",
            "activities": "activities.csv",
            "local_experiences": "local_experiences.csv",
            "food": "food.csv",
            "seasonality": "seasonality.csv",
        }

        for key, dataframe in cleaned.items():
            self.save(
                dataframe,
                filenames[key]
            )

        return cleaned
