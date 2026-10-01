from __future__ import annotations

from pathlib import Path
import re
import pandas as pd


class SmartTripDataCleaner:

    def __init__(self, output_dir: str | Path):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------
    # Generic helpers
    # ---------------------------------------------------------

    @staticmethod
    def clean_column_names(df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        df.columns = (
            df.columns
            .astype(str)
            .str.strip()
            .str.lower()
            .str.replace(r"[^a-z0-9]+", "_", regex=True)
            .str.strip("_")
        )

        # Known typo in the Excel file
        if "lomgitude" in df.columns:
            df = df.rename(columns={"lomgitude": "longitude"})

        return df

    @staticmethod
    def clean_text(value):
        if pd.isna(value):
            return None

        value = str(value)

        # Normalize excessive whitespace
        value = re.sub(r"\s+", " ", value)

        return value.strip()

    @staticmethod
    def parse_cost_range(value):
        """
        Converts values such as:

        600-1500
        400-900
        1500-3000
        600
        Rs. 500-1000

        into:

        min_cost
        max_cost
        avg_cost
        """

        if pd.isna(value):
            return {
                "min_cost": None,
                "max_cost": None,
                "avg_cost": None,
            }

        text = str(value).strip()

        # Extract numbers
        numbers = re.findall(r"\d+(?:\.\d+)?", text)

        if not numbers:
            return {
                "min_cost": None,
                "max_cost": None,
                "avg_cost": None,
            }

        numbers = [float(number) for number in numbers]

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

    @staticmethod
    def parse_duration(value):
        """
        Converts duration text into an approximate number of hours.

        Examples:

        1–3 hours       -> 2.0
        30–45 min       -> 0.625
        2-2.5 hrs       -> 2.25
        1 hr             -> 1.0
        """

        if pd.isna(value):
            return None

        text = str(value).lower().strip()

        # Normalize different dash characters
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

        if "min" in text:
            return average / 60

        return average

    # ---------------------------------------------------------
    # Individual sheet cleaners
    # ---------------------------------------------------------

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

        df["latitude"] = pd.to_numeric(
            df["latitude"],
            errors="coerce"
        )

        df["longitude"] = pd.to_numeric(
            df["longitude"],
            errors="coerce"
        )

        return df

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

        df["visit_duration_hours"] = (
            df["estimated_visit_duration"]
            .apply(self.parse_duration)
        )

        return df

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

        costs = df["estimated_cost_npr"].apply(
            self.parse_cost_range
        )

        cost_df = pd.DataFrame(costs.tolist())

        df["min_cost_npr"] = cost_df["min_cost"]
        df["max_cost_npr"] = cost_df["max_cost"]
        df["avg_cost_npr"] = cost_df["avg_cost"]

        return df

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

        costs = df["estimated_cost_npr"].apply(
            self.parse_cost_range
        )

        cost_df = pd.DataFrame(costs.tolist())

        df["min_cost_npr"] = cost_df["min_cost"]
        df["max_cost_npr"] = cost_df["max_cost"]
        df["avg_cost_npr"] = cost_df["avg_cost"]

        df["duration_hours"] = (
            df["duration"]
            .apply(self.parse_duration)
        )

        return df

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

    # ---------------------------------------------------------
    # Save helper
    # ---------------------------------------------------------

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

    # ---------------------------------------------------------
    # Full cleaning pipeline
    # ---------------------------------------------------------

    def process(self, sheets: dict[str, pd.DataFrame]):

        cleaned = {}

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

        # Save processed datasets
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