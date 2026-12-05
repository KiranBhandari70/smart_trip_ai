# Feature engineering module that transforms cleaned Smart Trip AI datasets into machine-learning-ready CSV tables.
# It one-hot encodes multi-label categories, prepares numeric cost/duration features, and builds normalized search text.

from __future__ import annotations

from pathlib import Path
import re

import numpy as np
import pandas as pd
from sklearn.preprocessing import MultiLabelBinarizer, StandardScaler


# Main feature builder class for attractions, activities, local food, cultural experiences, and destinations.
class SmartTripFeatureEngineer:

    # Saves the directory path where cleaned CSV inputs live and engineered feature CSVs will be written.
    def __init__(self, processed_dir: str | Path):
        self.processed_dir = Path(processed_dir)


    # Lowercases text, expands ampersands to "and", strips punctuation, and returns clean keyword search text.
    @staticmethod
    def normalize_text(value) -> str:
        if pd.isna(value):
            return ""

        value = str(value).lower().strip()

        # Replace symbols and extra spaces so TF-IDF and keyword matching work consistently.
        value = value.replace("&", "and")
        value = re.sub(r"[^a-z0-9,\-/ ]+", " ", value)
        value = re.sub(r"\s+", " ", value)

        return value.strip()

    # Splits a delimited category cell (separated by /, comma, pipe, or ampersand) into a clean list of lowercase tags.
    @staticmethod
    def split_categories(value) -> list[str]:

        if pd.isna(value):
            return []

        value = str(value)

        parts = re.split(
            r"[/,|;&]+",
            value
        )

        return [
            part.strip().lower()
            for part in parts
            if part.strip()
        ]

    # Returns the list of all numeric column names found inside a pandas DataFrame.
    @staticmethod
    def numerical_columns(df):
        return df.select_dtypes(
            include=[np.number]
        ).columns.tolist()


    # One-hot encodes a multi-category text column using MultiLabelBinarizer and returns the updated DataFrame and new column names.
    def encode_categories(
        self,
        df: pd.DataFrame,
        column: str,
        prefix: str
    ):

        # Return unchanged when the target category column does not exist in the DataFrame.
        if column not in df.columns:
            return df, []

        # Split raw text tags into lists and fit a binary indicator matrix across all unique categories.
        values = df[column].apply(
            self.split_categories
        )

        mlb = MultiLabelBinarizer()

        encoded = mlb.fit_transform(values)

        feature_names = [
            f"{prefix}_{category.replace(' ', '_')}"
            for category in mlb.classes_
        ]

        # Attach the binary category columns alongside the original DataFrame columns.
        encoded_df = pd.DataFrame(
            encoded,
            columns=feature_names,
            index=df.index
        )

        df = pd.concat(
            [df, encoded_df],
            axis=1
        )

        return df, feature_names


    # Builds binary category indicators, coordinates, duration, and combined search_text features for attractions.
    def build_attraction_features(
        self,
        attractions: pd.DataFrame
    ):

        df = attractions.copy()

        feature_columns = []


        # Encode attraction categories into binary indicator columns.
        df, columns = self.encode_categories(
            df,
            "category",
            "category"
        )

        feature_columns.extend(columns)


        # Ensure latitude and longitude are numeric features for geographic distance calculations.
        df["latitude"] = pd.to_numeric(
            df["latitude"],
            errors="coerce"
        )

        df["longitude"] = pd.to_numeric(
            df["longitude"],
            errors="coerce"
        )

        feature_columns.extend([
            "latitude",
            "longitude"
        ])


        # Fill missing visit durations with a 1-hour default so every attraction can be scheduled.
        df["visit_duration_hours"] = pd.to_numeric(
            df["visit_duration_hours"],
            errors="coerce"
        ).fillna(1.0)

        feature_columns.append(
            "visit_duration_hours"
        )


        # Concatenate name, category, and description into one normalized text field for similarity ranking.
        df["search_text"] = (
            df["attraction_name"].fillna("")
            + " "
            + df["category"].fillna("")
            + " "
            + df["description"].fillna("")
        ).apply(self.normalize_text)

        return df, feature_columns


    # Builds encoded category flags, numeric NPR cost columns, and search_text features for activities.
    def build_activity_features(
        self,
        activities: pd.DataFrame
    ):

        df = activities.copy()

        feature_columns = []


        # Encode activity categories into binary feature columns.
        df, columns = self.encode_categories(
            df,
            "category",
            "activity_category"
        )

        feature_columns.extend(columns)


        # Convert min, max, and average NPR cost columns to numbers, defaulting missing values to zero.
        cost_columns = [
            "min_cost_npr",
            "max_cost_npr",
            "avg_cost_npr"
        ]

        for column in cost_columns:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            ).fillna(0)

        feature_columns.extend(cost_columns)


        # Build normalized search text from the activity name and category.
        df["search_text"] = (
            df["activity_name"].fillna("")
            + " "
            + df["category"].fillna("")
        ).apply(self.normalize_text)

        return df, feature_columns


    # Builds encoded food type, meal type, dining style, average cost, and search_text features for local food items.
    def build_food_features(
        self,
        food: pd.DataFrame
    ):

        df = food.copy()

        feature_columns = []


        # One-hot encode cuisine/food type, meal slot, and dining experience style.
        df, columns = self.encode_categories(
            df,
            "food_type",
            "food_type"
        )

        feature_columns.extend(columns)


        df, columns = self.encode_categories(
            df,
            "meal_type",
            "meal"
        )

        feature_columns.extend(columns)


        df, columns = self.encode_categories(
            df,
            "experience_type",
            "food_experience"
        )

        feature_columns.extend(columns)


        # Ensure average food cost in NPR is numeric with zero as fallback.
        df["average_cost_npr"] = pd.to_numeric(
            df["average_cost_npr"],
            errors="coerce"
        ).fillna(0)

        feature_columns.append(
            "average_cost_npr"
        )


        # Combine food name, food type, and description into normalized text for interest matching.
        df["search_text"] = (
            df["food_name"].fillna("")
            + " "
            + df["food_type"].fillna("")
            + " "
            + df["description"].fillna("")
        ).apply(self.normalize_text)

        return df, feature_columns


    # Builds encoded experience type, host interaction level, NPR costs, and duration features for local experiences.
    def build_experience_features(
        self,
        experiences: pd.DataFrame
    ):

        df = experiences.copy()

        feature_columns = []


        # Encode experience category and community interaction level into binary columns.
        df, columns = self.encode_categories(
            df,
            "experience_type",
            "experience"
        )

        feature_columns.extend(columns)


        df, columns = self.encode_categories(
            df,
            "interaction_level",
            "interaction"
        )

        feature_columns.extend(columns)


        # Convert cost range columns to clean numbers and fill missing durations with 1 hour.
        for column in [
            "min_cost_npr",
            "max_cost_npr",
            "avg_cost_npr"
        ]:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            ).fillna(0)

        feature_columns.extend([
            "min_cost_npr",
            "max_cost_npr",
            "avg_cost_npr"
        ])


        df["duration_hours"] = pd.to_numeric(
            df["duration_hours"],
            errors="coerce"
        ).fillna(1)

        feature_columns.append(
            "duration_hours"
        )

        return df, feature_columns


    # Builds encoded destination_type flags and numeric coordinates for destinations.
    def build_destination_features(
        self,
        destinations: pd.DataFrame
    ):

        df = destinations.copy()

        feature_columns = []


        # Encode destination types (such as trekking, heritage, or nature) and coerce GPS coordinates.
        df, columns = self.encode_categories(
            df,
            "destination_type",
            "destination_type"
        )

        feature_columns.extend(columns)


        df["latitude"] = pd.to_numeric(
            df["latitude"],
            errors="coerce"
        )

        df["longitude"] = pd.to_numeric(
            df["longitude"],
            errors="coerce"
        )

        feature_columns.extend([
            "latitude",
            "longitude"
        ])

        return df, feature_columns


    # Standardizes selected numeric feature columns to zero mean and unit variance using StandardScaler.
    def scale_features(
        self,
        df: pd.DataFrame,
        feature_columns: list[str]
    ):

        available = [
            column
            for column in feature_columns
            if column in df.columns
        ]

        if not available:
            return df, None

        # Replace missing values with zero and fit StandardScaler across the feature matrix.
        matrix = df[available].fillna(0)

        scaler = StandardScaler()

        scaled = scaler.fit_transform(
            matrix
        )

        scaled_columns = [
            f"feature_{i}"
            for i in range(scaled.shape[1])
        ]

        scaled_df = pd.DataFrame(
            scaled,
            columns=scaled_columns,
            index=df.index
        )

        return scaled_df, scaler


    # Writes an engineered feature DataFrame to disk as a UTF-8-SIG CSV file.
    @staticmethod
    def save(
        df: pd.DataFrame,
        path: Path
    ):

        df.to_csv(
            path,
            index=False,
            encoding="utf-8-sig"
        )

        print(
            f"Saved features: {path}"
        )


    # Loads all five cleaned CSV tables, builds their ML feature columns, and saves the *_features.csv files.
    def process(self):

        print("\n========================================")
        print("SMARTTRIP AI - FEATURE ENGINEERING")
        print("========================================")


        # Read the cleaned base CSV datasets from the processed data folder.
        attractions = pd.read_csv(
            self.processed_dir / "attractions.csv"
        )

        activities = pd.read_csv(
            self.processed_dir / "activities.csv"
        )

        food = pd.read_csv(
            self.processed_dir / "food.csv"
        )

        experiences = pd.read_csv(
            self.processed_dir / "local_experiences.csv"
        )

        destinations = pd.read_csv(
            self.processed_dir / "destinations.csv"
        )


        # Generate feature-enriched DataFrames and track feature counts for each travel entity type.
        attraction_df, attraction_features = (
            self.build_attraction_features(
                attractions
            )
        )

        activity_df, activity_features = (
            self.build_activity_features(
                activities
            )
        )

        food_df, food_features = (
            self.build_food_features(
                food
            )
        )

        experience_df, experience_features = (
            self.build_experience_features(
                experiences
            )
        )

        destination_df, destination_features = (
            self.build_destination_features(
                destinations
            )
        )


        # Save each feature table to disk so the RecommendationRanker can load them fast at runtime.
        self.save(
            attraction_df,
            self.processed_dir / "attractions_features.csv"
        )

        self.save(
            activity_df,
            self.processed_dir / "activities_features.csv"
        )

        self.save(
            food_df,
            self.processed_dir / "food_features.csv"
        )

        self.save(
            experience_df,
            self.processed_dir / "experiences_features.csv"
        )

        self.save(
            destination_df,
            self.processed_dir / "destinations_features.csv"
        )


        # Print a summary of how many numerical/encoded feature columns were created per dataset.
        print("\nFeature counts:")

        print(
            f"Attractions: "
            f"{len(attraction_features)}"
        )

        print(
            f"Activities: "
            f"{len(activity_features)}"
        )

        print(
            f"Food: "
            f"{len(food_features)}"
        )

        print(
            f"Experiences: "
            f"{len(experience_features)}"
        )

        print(
            f"Destinations: "
            f"{len(destination_features)}"
        )

        print("\n========================================")
        print("FEATURE ENGINEERING COMPLETE")
        print("========================================")


# Run the full feature engineering pipeline when this module is executed directly.
if __name__ == "__main__":

    BASE_DIR = Path(__file__).resolve().parent.parent

    PROCESSED_DIR = (
        BASE_DIR
        / "data"
        / "processed"
    )

    engineer = SmartTripFeatureEngineer(
        PROCESSED_DIR
    )

    engineer.process()
