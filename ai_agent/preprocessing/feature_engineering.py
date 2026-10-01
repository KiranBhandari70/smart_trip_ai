from __future__ import annotations

from pathlib import Path
import re

import numpy as np
import pandas as pd
from sklearn.preprocessing import MultiLabelBinarizer, StandardScaler


class SmartTripFeatureEngineer:

    def __init__(self, processed_dir: str | Path):
        self.processed_dir = Path(processed_dir)

    # =========================================================
    # Helpers
    # =========================================================

    @staticmethod
    def normalize_text(value) -> str:
        if pd.isna(value):
            return ""

        value = str(value).lower().strip()

        value = value.replace("&", "and")
        value = re.sub(r"[^a-z0-9,\-/ ]+", " ", value)
        value = re.sub(r"\s+", " ", value)

        return value.strip()

    @staticmethod
    def split_categories(value) -> list[str]:
        """
        Handles values such as:

        Nature / Lake
        Water / Adventure
        Street Food / Restaurant
        Culture / Music
        """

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

    @staticmethod
    def numerical_columns(df):
        return df.select_dtypes(
            include=[np.number]
        ).columns.tolist()

    # =========================================================
    # Category encoding
    # =========================================================

    def encode_categories(
        self,
        df: pd.DataFrame,
        column: str,
        prefix: str
    ):
        """
        Multi-label one-hot encoding.

        Example:

        category = "Nature / Lake"

        becomes:

        category_nature = 1
        category_lake = 1
        """

        if column not in df.columns:
            return df, []

        values = df[column].apply(
            self.split_categories
        )

        mlb = MultiLabelBinarizer()

        encoded = mlb.fit_transform(values)

        feature_names = [
            f"{prefix}_{category.replace(' ', '_')}"
            for category in mlb.classes_
        ]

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

    # =========================================================
    # Attractions
    # =========================================================

    def build_attraction_features(
        self,
        attractions: pd.DataFrame
    ):

        df = attractions.copy()

        feature_columns = []

        # -----------------------------------------
        # Category
        # -----------------------------------------

        df, columns = self.encode_categories(
            df,
            "category",
            "category"
        )

        feature_columns.extend(columns)

        # -----------------------------------------
        # Coordinates
        # -----------------------------------------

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

        # -----------------------------------------
        # Visit duration
        # -----------------------------------------

        df["visit_duration_hours"] = pd.to_numeric(
            df["visit_duration_hours"],
            errors="coerce"
        ).fillna(1.0)

        feature_columns.append(
            "visit_duration_hours"
        )

        # -----------------------------------------
        # Text features
        # -----------------------------------------

        df["search_text"] = (
            df["attraction_name"].fillna("")
            + " "
            + df["category"].fillna("")
            + " "
            + df["description"].fillna("")
        ).apply(self.normalize_text)

        return df, feature_columns

    # =========================================================
    # Activities
    # =========================================================

    def build_activity_features(
        self,
        activities: pd.DataFrame
    ):

        df = activities.copy()

        feature_columns = []

        # -----------------------------------------
        # Category
        # -----------------------------------------

        df, columns = self.encode_categories(
            df,
            "category",
            "activity_category"
        )

        feature_columns.extend(columns)

        # -----------------------------------------
        # Costs
        # -----------------------------------------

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

        # -----------------------------------------
        # Text
        # -----------------------------------------

        df["search_text"] = (
            df["activity_name"].fillna("")
            + " "
            + df["category"].fillna("")
        ).apply(self.normalize_text)

        return df, feature_columns

    # =========================================================
    # Food
    # =========================================================

    def build_food_features(
        self,
        food: pd.DataFrame
    ):

        df = food.copy()

        feature_columns = []

        # -----------------------------------------
        # Food type
        # -----------------------------------------

        df, columns = self.encode_categories(
            df,
            "food_type",
            "food_type"
        )

        feature_columns.extend(columns)

        # -----------------------------------------
        # Meal type
        # -----------------------------------------

        df, columns = self.encode_categories(
            df,
            "meal_type",
            "meal"
        )

        feature_columns.extend(columns)

        # -----------------------------------------
        # Experience type
        # -----------------------------------------

        df, columns = self.encode_categories(
            df,
            "experience_type",
            "food_experience"
        )

        feature_columns.extend(columns)

        # -----------------------------------------
        # Cost
        # -----------------------------------------

        df["average_cost_npr"] = pd.to_numeric(
            df["average_cost_npr"],
            errors="coerce"
        ).fillna(0)

        feature_columns.append(
            "average_cost_npr"
        )

        # -----------------------------------------
        # Text
        # -----------------------------------------

        df["search_text"] = (
            df["food_name"].fillna("")
            + " "
            + df["food_type"].fillna("")
            + " "
            + df["description"].fillna("")
        ).apply(self.normalize_text)

        return df, feature_columns

    # =========================================================
    # Local Experiences
    # =========================================================

    def build_experience_features(
        self,
        experiences: pd.DataFrame
    ):

        df = experiences.copy()

        feature_columns = []

        # -----------------------------------------
        # Experience type
        # -----------------------------------------

        df, columns = self.encode_categories(
            df,
            "experience_type",
            "experience"
        )

        feature_columns.extend(columns)

        # -----------------------------------------
        # Interaction level
        # -----------------------------------------

        df, columns = self.encode_categories(
            df,
            "interaction_level",
            "interaction"
        )

        feature_columns.extend(columns)

        # -----------------------------------------
        # Cost
        # -----------------------------------------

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

        # -----------------------------------------
        # Duration
        # -----------------------------------------

        df["duration_hours"] = pd.to_numeric(
            df["duration_hours"],
            errors="coerce"
        ).fillna(1)

        feature_columns.append(
            "duration_hours"
        )

        return df, feature_columns

    # =========================================================
    # Destinations
    # =========================================================

    def build_destination_features(
        self,
        destinations: pd.DataFrame
    ):

        df = destinations.copy()

        feature_columns = []

        # -----------------------------------------
        # Destination type
        # -----------------------------------------

        df, columns = self.encode_categories(
            df,
            "destination_type",
            "destination_type"
        )

        feature_columns.extend(columns)

        # -----------------------------------------
        # Coordinates
        # -----------------------------------------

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

    # =========================================================
    # Standardization
    # =========================================================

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

    # =========================================================
    # Save
    # =========================================================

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

    # =========================================================
    # Full pipeline
    # =========================================================

    def process(self):

        print("\n========================================")
        print("SMARTTRIP AI - FEATURE ENGINEERING")
        print("========================================")

        # -----------------------------------------
        # Load processed datasets
        # -----------------------------------------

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

        # -----------------------------------------
        # Build features
        # -----------------------------------------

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

        # -----------------------------------------
        # Save feature datasets
        # -----------------------------------------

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

        # -----------------------------------------
        # Summary
        # -----------------------------------------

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