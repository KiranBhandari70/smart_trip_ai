from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors


class AttractionKNN:

    # ---------------------------------------------------------
    # SMARTTRIP INTEREST TAXONOMY
    # ---------------------------------------------------------

    INTEREST_MAPPING = {

        "nature": [
            "nature",
            "natural",
            "lake",
            "wetland",
            "forest",
            "waterfall",
            "river",
            "garden",
            "park",
            "tea garden",
            "geological",
            "landscape",
        ],

        "adventure": [
            "adventure",
            "paragliding",
            "rafting",
            "camping",
            "outdoor",
            "caving",
            "rock climbing",
            "boating",
            "zipline",
            "cycling",
        ],

        "hiking": [
            "hiking",
            "hike",
            "trekking",
            "trail",
            "nature trail",
            "mountain",
            "walking",
            "hill",
            "forest",
        ],

        "culture": [
            "culture",
            "cultural",
            "village",
            "community",
            "local",
            "traditional",
            "ethnic",
            "tea garden",
            "market",
        ],

        "heritage": [
            "heritage",
            "historic",
            "historical",
            "palace",
            "fort",
            "museum",
            "monument",
            "archaeological",
            "architecture",
        ],

        "religious": [
            "religious",
            "temple",
            "monastery",
            "shrine",
            "stupa",
            "sacred",
            "church",
            "mosque",
        ],

        "wildlife": [
            "wildlife",
            "national park",
            "bird",
            "birdwatching",
            "jungle",
            "safari",
            "conservation",
            "forest",
            "red panda",
            "leopard",
            "thar",
            "bear",
        ],

        "scenic": [
            "scenic",
            "viewpoint",
            "panorama",
            "sunrise",
            "sunset",
            "mountain",
            "lake",
            "valley",
            "gorge",
            "waterfall",
            "landscape",
        ],

        "food": [
            "food",
            "cafe",
            "restaurant",
            "culinary",
            "market",
            "local food",
        ],

        "wellness": [
            "wellness",
            "spa",
            "meditation",
            "yoga",
            "hot spring",
            "relaxation",
        ],
    }

    # ---------------------------------------------------------
    # INITIALIZATION
    # ---------------------------------------------------------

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

        # Create multi-interest representation
        self._create_interest_features()

        self.interest_columns = [
            column
            for column in self.data.columns
            if column.startswith("interest_")
        ]

        # -----------------------------------------------------
        # KNN FEATURES
        #
        # IMPORTANT:
        # These are binary multi-label features.
        # Do NOT StandardScale them.
        # -----------------------------------------------------

        self.X = (
            self.data[self.interest_columns]
            .fillna(0)
            .astype(float)
            .values
        )

        self.model = NearestNeighbors(
            n_neighbors=min(
                self.n_neighbors,
                len(self.data),
            ),
            metric="cosine",
            algorithm="brute",
        )

        self.model.fit(self.X)

    # ---------------------------------------------------------
    # CREATE INTEREST FEATURES
    # ---------------------------------------------------------

    def _create_interest_features(self):

        interest_features = {}

        # Combine category + description
        #
        # Category alone is too limited.
        # For example:
        #
        # Forest
        #
        # description:
        # "wildlife including red panda, leopard..."
        #
        # This allows the attraction to become:
        #
        # nature + hiking + wildlife
        #
        for interest, keywords in self.INTEREST_MAPPING.items():

            values = []

            for _, row in self.data.iterrows():

                category = str(
                    row.get("category", "")
                ).lower()

                description = str(
                    row.get("description", "")
                ).lower()

                search_text = (
                    f"{category} {description}"
                )

                match = any(
                    keyword.lower() in search_text
                    for keyword in keywords
                )

                values.append(
                    1 if match else 0
                )

            interest_features[
                f"interest_{interest}"
            ] = values

        interest_dataframe = pd.DataFrame(
            interest_features,
            index=self.data.index,
        )

        self.data = pd.concat(
            [
                self.data,
                interest_dataframe,
            ],
            axis=1,
        )

    # ---------------------------------------------------------
    # BUILD USER PREFERENCE VECTOR
    # ---------------------------------------------------------

    def build_preference_vector(self, interests):

        vector = np.zeros(
            len(self.interest_columns),
            dtype=float,
        )

        normalized_interests = {
            str(interest)
            .strip()
            .lower()
            for interest in interests
        }

        # Direct SmartTrip interest matching
        for index, column in enumerate(
            self.interest_columns
        ):

            interest_name = column.replace(
                "interest_",
                "",
            )

            if interest_name in normalized_interests:

                vector[index] = 1.0

        return vector

    # ---------------------------------------------------------
    # CALCULATE INTEREST MATCH
    # ---------------------------------------------------------

    def calculate_interest_match(
        self,
        attraction_vector,
        preference_vector,
    ):

        user_interests = np.sum(
            preference_vector
        )

        if user_interests == 0:

            return 0.0

        matched_interests = np.sum(
            attraction_vector * preference_vector
        )

        # Percentage of requested interests
        #
        # Example:
        #
        # User:
        # nature + adventure
        #
        # Attraction:
        # nature + adventure + scenic
        #
        # Match = 2 / 2 = 1.0
        #

        return float(
            matched_interests / user_interests
        )

    # ---------------------------------------------------------
    # RECOMMEND
    # ---------------------------------------------------------

    def recommend(
        self,
        interests,
        top_k=10,
    ):

        preference_vector = (
            self.build_preference_vector(
                interests
            )
        )

        # -----------------------------------------------------
        # No recognized interests
        # -----------------------------------------------------

        if not np.any(preference_vector):

            return []

        # -----------------------------------------------------
        # Retrieve more candidates than needed.
        #
        # We retrieve 3x top_k and then calculate our own
        # ranking using interest coverage.
        # -----------------------------------------------------

        number_of_neighbors = min(
            max(top_k * 3, top_k),
            len(self.data),
        )

        distances, indices = (
            self.model.kneighbors(
                [preference_vector],
                n_neighbors=number_of_neighbors,
            )
        )

        recommendations = []

        # -----------------------------------------------------
        # Process candidates
        # -----------------------------------------------------

        for distance, index in zip(
            distances[0],
            indices[0],
        ):

            attraction = self.data.iloc[index]

            attraction_vector = (
                self.data.iloc[index][
                    self.interest_columns
                ]
                .astype(float)
                .values
            )

            # Raw cosine similarity from KNN
            knn_similarity = max(
                0.0,
                1.0 - float(distance),
            )

            # How many requested interests does this
            # attraction actually satisfy?
            interest_match = (
                self.calculate_interest_match(
                    attraction_vector,
                    preference_vector,
                )
            )

            # Number of SmartTrip interests assigned
            attraction_interest_count = int(
                np.sum(attraction_vector)
            )

            matched_interest_names = []

            for i, column in enumerate(
                self.interest_columns
            ):

                if (
                    preference_vector[i] == 1
                    and attraction_vector[i] == 1
                ):

                    matched_interest_names.append(
                        column.replace(
                            "interest_",
                            "",
                        )
                    )

            # -------------------------------------------------
            # Final candidate score
            #
            # Interest coverage is more important than
            # the raw KNN similarity.
            # -------------------------------------------------

            final_score = (
                0.70 * interest_match
                + 0.30 * knn_similarity
            )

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

                    "latitude": attraction[
                        "latitude"
                    ],

                    "longitude": attraction[
                        "longitude"
                    ],

                    "visit_duration_hours": attraction[
                        "visit_duration_hours"
                    ],

                    "matched_interests":
                        matched_interest_names,

                    "interest_match":
                        round(
                            interest_match,
                            4,
                        ),

                    "knn_similarity":
                        round(
                            knn_similarity,
                            4,
                        ),

                    "score":
                        round(
                            final_score,
                            4,
                        ),

                    "interest_count":
                        attraction_interest_count,
                }
            )

        # -----------------------------------------------------
        # Sort by final score
        # -----------------------------------------------------

        recommendations.sort(
            key=lambda item: (
                item["score"],
                item["interest_match"],
                item["knn_similarity"],
            ),
            reverse=True,
        )

        return recommendations[:top_k]

    # ---------------------------------------------------------
    # PRINT RECOMMENDATIONS
    # ---------------------------------------------------------

    def print_recommendations(
        self,
        recommendations,
    ):

        print("\n" + "=" * 55)

        print(
            "SMARTTRIP AI - "
            "INTEREST-BASED RECOMMENDATIONS"
        )

        print("=" * 55)

        if not recommendations:

            print(
                "\nNo matching attractions found."
            )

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
                f"Matched Interests: "
                f"{', '.join(attraction['matched_interests'])}"
            )

            print(
                f"Interest Match: "
                f"{attraction['interest_match']:.4f}"
            )

            print(
                f"KNN Similarity: "
                f"{attraction['knn_similarity']:.4f}"
            )

            print(
                f"Final Score: "
                f"{attraction['score']:.4f}"
            )

            print(
                f"Duration: "
                f"{attraction['visit_duration_hours']:.2f} "
                f"hours"
            )

            print(
                f"Description: "
                f"{attraction['description']}"
            )


# -------------------------------------------------------------
# TEST
# -------------------------------------------------------------

if __name__ == "__main__":

    knn = AttractionKNN(
        n_neighbors=15
    )

    user_interests = [
        "nature",
        "adventure",
    ]

    recommendations = knn.recommend(
        interests=user_interests,
        top_k=10,
    )

    knn.print_recommendations(
        recommendations
    )