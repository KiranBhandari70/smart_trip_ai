from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler


class AttractionKNN:

    def __init__(self, n_neighbors=15):

        self.n_neighbors = n_neighbors

        base_dir = Path(__file__).resolve().parents[2]

        self.data_path = (
            base_dir
            / "data"
            / "processed"
            / "attractions_features.csv"
        )

        self.data = pd.read_csv(self.data_path)

        # Category features generated during feature engineering.
        self.category_columns = [
            column
            for column in self.data.columns
            if column.startswith("category_")
        ]

        self.feature_columns = (
            self.category_columns
            + ["visit_duration_hours"]
        )

        self.feature_columns = [
            column
            for column in self.feature_columns
            if column in self.data.columns
        ]

        self.scaler = StandardScaler()

        X = self.data[self.feature_columns].copy()

        X = X.apply(
            pd.to_numeric,
            errors="coerce",
        )

        X = X.fillna(0)

        self.X_scaled = self.scaler.fit_transform(X)

        self.model = NearestNeighbors(
            n_neighbors=min(
                self.n_neighbors,
                len(self.data),
            ),
            metric="cosine",
            algorithm="brute",
        )

        self.model.fit(self.X_scaled)

    # ---------------------------------------------------------
    # PREFERENCE UNDERSTANDING
    # ---------------------------------------------------------

    def build_preference_vector(
        self,
        interests,
        preferred_duration=None,
    ):
        """
        Convert user interests into the same feature
        representation used by the attraction dataset.
        """

        vector = np.zeros(
            len(self.feature_columns),
            dtype=float,
        )

        normalized_interests = {
            str(interest).strip().lower()
            for interest in interests
        }

        for index, column in enumerate(
            self.feature_columns
        ):

            if column.startswith("category_"):

                category = (
                    column
                    .replace("category_", "")
                    .replace("_", " ")
                    .lower()
                )

                if category in normalized_interests:

                    vector[index] = 1.0

                # Allow partial matches.
                else:

                    for interest in normalized_interests:

                        if (
                            interest in category
                            or category in interest
                        ):
                            vector[index] = 1.0
                            break

        # Match preferred visit duration.
        if (
            preferred_duration is not None
            and "visit_duration_hours"
            in self.feature_columns
        ):

            duration_index = self.feature_columns.index(
                "visit_duration_hours"
            )

            vector[duration_index] = float(
                preferred_duration
            )

        return vector

    # ---------------------------------------------------------
    # RECOMMENDATIONS
    # ---------------------------------------------------------

    def recommend(
        self,
        interests,
        top_k=10,
        preferred_duration=None,
        destination_id=None,
    ):
        """
        Recommend attractions based on user preferences.
        """

        preference_vector = (
            self.build_preference_vector(
                interests=interests,
                preferred_duration=preferred_duration,
            )
        )

        preference_dataframe = pd.DataFrame(
            [preference_vector],
            columns=self.feature_columns,
        )

        preference_scaled = (
            self.scaler.transform(
                preference_dataframe
            )
        )

        number_of_neighbors = min(
            max(top_k * 3, top_k),
            len(self.data),
        )

        distances, indices = (
            self.model.kneighbors(
                preference_scaled,
                n_neighbors=number_of_neighbors,
            )
        )

        recommendations = []

        for distance, index in zip(
            distances[0],
            indices[0],
        ):

            attraction = self.data.iloc[index]

            # Optional destination filtering.
            if (
                destination_id is not None
                and str(
                    attraction["destination_id"]
                ).strip()
                != str(destination_id).strip()
            ):
                continue

            similarity = 1 - distance

            recommendations.append(
                {
                    "attraction_id": attraction[
                        "attraction_id"
                    ],
                    "attraction_name": attraction[
                        "attraction_name"
                    ],
                    "destination_id": attraction[
                        "destination_id"
                    ],
                    "category": attraction[
                        "category"
                    ],
                    "description": attraction[
                        "description"
                    ],
                    "visit_duration_hours": attraction[
                        "visit_duration_hours"
                    ],
                    "similarity": round(
                        float(similarity),
                        4,
                    ),
                }
            )

            if len(recommendations) >= top_k:
                break

        return recommendations

    # ---------------------------------------------------------
    # DISPLAY
    # ---------------------------------------------------------

    def print_recommendations(
        self,
        recommendations,
    ):

        print("\n" + "=" * 40)
        print("SMARTTRIP AI - ATTRACTION RECOMMENDATIONS")
        print("=" * 40)

        if not recommendations:

            print("\nNo matching attractions found.")

            return

        for number, attraction in enumerate(
            recommendations,
            start=1,
        ):

            print(
                f"\n{number}. "
                f"{attraction['attraction_name']}"
            )

            print(
                f"Category: "
                f"{attraction['category']}"
            )

            print(
                f"Destination: "
                f"{attraction['destination_id']}"
            )

            print(
                f"Similarity: "
                f"{attraction['similarity']:.4f}"
            )

            print(
                f"Duration: "
                f"{attraction['visit_duration_hours']:.2f} hours"
            )

            print(
                f"Description: "
                f"{attraction['description']}"
            )


if __name__ == "__main__":

    knn = AttractionKNN(
        n_neighbors=15
    )

    # Example SmartTrip user.
    user_preferences = {
        "interests": [
            "nature",
            "adventure",
        ],
        "preferred_duration": 2,
    }

    recommendations = knn.recommend(
        interests=user_preferences[
            "interests"
        ],
        preferred_duration=user_preferences[
            "preferred_duration"
        ],
        top_k=10,
    )

    knn.print_recommendations(
        recommendations
    )