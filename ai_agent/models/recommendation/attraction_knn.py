# Tourist attraction recommender using K-Nearest Neighbors (KNN) for Smart Trip AI.
# Converts each attraction's category, name, and description into a 10-topic binary interest vector
# (such as nature, heritage, adventure, food, and hiking), then uses cosine similarity
# to retrieve the attractions that best match the traveler's chosen interests.

import os
import sys
import numpy as np
import pandas as pd

from sklearn.neighbors import NearestNeighbors


# Resolve the ai_agent project root and path to the processed attractions dataset.
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(
    os.path.join(CURRENT_DIR, "..", "..")
)

DATA_DIR = os.path.join(
    PROJECT_ROOT,
    "data",
    "processed"
)

ATTRACTIONS_FILE = os.path.join(
    DATA_DIR,
    "attractions_features.csv"
)


# Multi-interest K-Nearest Neighbors recommender for tourist attractions across Nepal.
# Builds 10 binary interest columns and matches them against a traveler's preference vector.
class AttractionKNN:


    # Keyword dictionary mapping each of the 10 travel interest themes to related terms.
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
            "botanical",
        ],

        "adventure": [
            "adventure",
            "paragliding",
            "rafting",
            "camping",
            "outdoor",
            "caving",
            "rock climbing",
            "climbing",
            "boating",
            "zipline",
            "cycling",
        ],

        "hiking": [
            "hiking",
            "hike",
            "trekking",
            "trek",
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
            "handicraft",
            "craft",
            "textile",
            "garment",
            "workshop",
            "traditional industry",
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
            "durbar",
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
            "street food",
            "food market",
            "food street",
            "bakery",
            "bar",
            "pub",
            "dining",
            "meal",
            "cuisine",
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


    # Loads the attractions CSV, builds binary interest features, and trains full and core KNN indexes.
    def __init__(self):

        if not os.path.exists(ATTRACTIONS_FILE):
            raise FileNotFoundError(
                f"Attractions feature file not found:\n"
                f"{ATTRACTIONS_FILE}"
            )

        self.attractions = pd.read_csv(
            ATTRACTIONS_FILE
        )

        # Populate binary 0/1 interest_* columns from attraction category, name, and description.
        self._create_interest_features()

        self.interest_columns = [
            column
            for column in self.attractions.columns
            if column.startswith("interest_")
        ]

        if not self.interest_columns:
            raise ValueError(
                "No interest feature columns were created."
            )

        # Build the numeric feature matrix X where each row is an attraction's 10-topic interest vector.
        self.X = (
            self.attractions[
                self.interest_columns
            ]
            .fillna(0)
            .astype(float)
            .values
        )

        # Fit cosine NearestNeighbors over the full attraction catalog and over the curated core subset.
        self.knn = NearestNeighbors(
            metric="cosine",
            algorithm="brute"
        )

        self.knn.fit(self.X)

        self._core_count = min(365, len(self.attractions))
        self.core_knn = NearestNeighbors(
            metric="cosine",
            algorithm="brute"
        )
        self.core_knn.fit(self.X[:self._core_count])


    # Assigns clean 0/1 flags for every interest_* column using category rules, name keywords,
    # exclusion lists (to prevent false positives like temples matching hiking), and description phrases.
    def _create_interest_features(self):


        # Category keywords that directly indicate an attraction belongs to each interest theme.
        category_mapping = {

            "nature": [
                "nature",
                "natural",
                "lake",
                "wetland",
                "forest",
                "waterfall",
                "river",
                "riverfront",
                "garden",
                "park",
                "botanical",
                "landscape",
                "geological",
            ],

            "adventure": [
                "adventure",
                "paragliding",
                "rafting",
                "camping",
                "outdoor",
                "caving",
                "rock climbing",
                "climbing",
                "boating",
                "zipline",
                "cycling",
            ],

            "hiking": [
                "hiking",
                "hike",
                "trek",
                "trekking",
                "trail",
                "nature trail",
                "walking trail",
                "hiking trail",
                "mountain trail",
            ],

            "culture": [
                "culture",
                "cultural",
                "village",
                "community",
                "local",
                "traditional",
                "ethnic",
                "handicraft",
                "craft",
                "textile",
                "garment",
                "workshop",
                "market",
                "traditional industry",
                "homestay",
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
                "durbar",
                "dzong",
                "royal",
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
                "gumba",
                "gompa",
            ],

            "wildlife": [
                "wildlife",
                "national park",
                "wildlife reserve",
                "bird",
                "birdwatching",
                "bird watching",
                "jungle",
                "safari",
                "conservation",
                "breeding centre",
                "breeding center",
                "red panda",
                "leopard",
                "thar",
                "bear",
            ],

            "scenic": [
                "scenic",
                "viewpoint",
                "view tower",
                "panorama",
                "sunrise",
                "sunset",
                "scenic view",
                "panoramic view",
                "mountain view",
                "valley view",
                "gorge",
            ],

            "food": [
                "food",
                "cafe",
                "restaurant",
                "culinary",
                "food market",
                "food street",
                "street food",
                "local food",
                "bakery",
                "bar",
                "pub",
                "dining",
                "meal",
                "cuisine",
            ],

            "wellness": [
                "wellness",
                "spa",
                "meditation",
                "yoga",
                "hot spring",
                "relaxation",
                "retreat",
                "healing",
                "wellness centre",
                "wellness center",
            ],
        }


        exclusions = {

            "adventure": [
                "temple",
                "monastery",
                "shrine",
                "stupa",
                "museum",
                "palace",
                "fort",
                "monument",
                "market",
                "textile",
                "garment",
                "handicraft",
                "craft",
                "traditional industry",
                "airport",
                "transport",
                "view tower",
            ],

            "hiking": [
                "temple",
                "monastery",
                "shrine",
                "stupa",
                "museum",
                "palace",
                "fort",
                "monument",
                "market",
                "airport",
                "transport",
                "restaurant",
                "cafe",
                "homestay",
                "view tower",
            ],

            "wildlife": [
                "temple",
                "monastery",
                "shrine",
                "stupa",
                "museum",
                "palace",
                "fort",
                "monument",
                "market",
                "textile",
                "garment",
                "handicraft",
                "craft",
                "homestay",
                "village",
                "cultural village",
                "cultural site",
                "airport",
                "transport",
            ],

            "scenic": [
                "temple",
                "monastery",
                "shrine",
                "stupa",
                "museum",
                "palace",
                "fort",
                "monument",
                "market",
                "textile",
                "garment",
                "handicraft",
                "craft",
                "airport",
                "transport",
                "restaurant",
                "cafe",
            ],

            "wellness": [
                "museum",
                "palace",
                "fort",
                "monument",
                "market",
                "textile",
                "garment",
                "handicraft",
                "airport",
                "transport",
                "viewpoint",
            ],
        }


        food_categories = [
            "cafe",
            "restaurant",
            "food",
            "food market",
            "food street",
            "culinary",
            "bakery",
            "dining",
            "street food",
            "local food",
            "bar",
            "pub",
        ]

        food_excluded_categories = [
            "handicraft",
            "handicraft market",
            "textile",
            "textile workshop",
            "garment",
            "traditional industry",
            "craft",
            "craft centre",
            "craft center",
            "museum",
            "temple",
            "monastery",
            "stupa",
            "palace",
            "fort",
            "monument",
            "viewpoint",
            "view tower",
            "botanical garden",
            "national park",
            "waterfall",
            "lake",
            "hill",
            "mountain",
            "trek",
            "trekking",
            "hiking",
            "airport",
            "transport",
        ]


        explicit_interest_names = {

            "adventure": [
                "paragliding",
                "rafting",
                "boating",
                "zipline",
                "rock climbing",
                "climbing",
                "caving",
                "camping",
                "cycling",
            ],

            "hiking": [
                "hiking trail",
                "hike",
                "hiking",
                "trek",
                "trekking",
                "trail",
                "nature trail",
            ],

            "wildlife": [
                "wildlife",
                "safari",
                "birdwatching",
                "bird watching",
                "breeding centre",
                "breeding center",
                "national park",
                "wildlife reserve",
            ],

            "scenic": [
                "viewpoint",
                "view tower",
                "panorama",
                "sunrise",
                "sunset",
                "scenic",
            ],

            "wellness": [
                "spa",
                "meditation",
                "yoga",
                "hot spring",
                "wellness",
                "retreat",
                "healing",
            ],
        }


        # Ensure all 10 interest_* columns exist on the DataFrame before computing flags.
        interest_columns = [
            f"interest_{interest}"
            for interest in self.INTEREST_MAPPING.keys()
        ]

        missing_columns = [
            column
            for column in interest_columns
            if column not in self.attractions.columns
        ]

        if missing_columns:

            new_columns = pd.DataFrame(
                0,
                index=self.attractions.index,
                columns=missing_columns,
            )

            self.attractions = pd.concat(
                [
                    self.attractions,
                    new_columns,
                ],
                axis=1,
            )


        feature_values = {
            column: []
            for column in interest_columns
        }


        # Inspect every attraction's category, name, and description to assign 1 or 0 per interest.
        for _, row in self.attractions.iterrows():

            category = str(
                row.get("category", "")
            ).lower().strip()

            name = str(
                row.get("attraction_name", "")
            ).lower().strip()

            description = str(
                row.get("description", "")
            ).lower().strip()


            name_category_text = (
                f"{name} {category}"
            ).strip()


            for interest in self.INTEREST_MAPPING.keys():

                matched = False


                # Special strict rule for food so general handicraft markets or temples are not mislabeled as dining.
                if interest == "food":

                    if any(
                        keyword in category
                        for keyword in food_categories
                    ):
                        matched = True

                    elif any(
                        keyword in category
                        for keyword in food_excluded_categories
                    ):
                        matched = False

                    else:

                        explicit_food_names = [
                            "food",
                            "cafe",
                            "restaurant",
                            "culinary",
                            "bakery",
                            "dining",
                            "street food",
                            "food market",
                            "food street",
                            "local food",
                            "local cuisine",
                        ]

                        if any(
                            keyword in name_category_text
                            for keyword in explicit_food_names
                        ):
                            matched = True


                else:

                    # Step 1: check if the attraction category directly matches the interest keywords.
                    category_keywords = category_mapping.get(
                        interest,
                        []
                    )


                    if any(
                        keyword in category
                        for keyword in category_keywords
                    ):
                        matched = True


                    # Step 2: check if the attraction's name explicitly mentions the activity or interest.
                    if not matched:

                        name_keywords = explicit_interest_names.get(
                            interest,
                            []
                        )

                        if any(
                            keyword in name
                            for keyword in name_keywords
                        ):
                            matched = True


                    # Step 3: if category is not excluded, check description for strong multi-word interest phrases.
                    if not matched:

                        excluded = exclusions.get(
                            interest,
                            []
                        )

                        category_is_excluded = any(
                            keyword in category
                            for keyword in excluded
                        )

                        if not category_is_excluded:

                            description_keywords = (
                                self.INTEREST_MAPPING.get(
                                    interest,
                                    []
                                )
                            )

                            description_match = any(
                                keyword in description
                                for keyword in description_keywords
                            )

                            if description_match:

                                strong_description_terms = {

                                    "nature": [
                                        "natural attraction",
                                        "natural area",
                                        "nature reserve",
                                        "botanical garden",
                                        "wetland",
                                        "waterfall",
                                        "river",
                                        "lake",
                                    ],

                                    "adventure": [
                                        "adventure",
                                        "paragliding",
                                        "rafting",
                                        "camping",
                                        "outdoor",
                                        "caving",
                                        "rock climbing",
                                        "climbing",
                                        "boating",
                                        "zipline",
                                        "cycling",
                                    ],

                                    "hiking": [
                                        "hiking trail",
                                        "trekking trail",
                                        "trek route",
                                        "hiking route",
                                        "walking trail",
                                    ],

                                    "culture": [
                                        "cultural village",
                                        "traditional culture",
                                        "local culture",
                                        "cultural experience",
                                        "traditional craft",
                                        "handicraft",
                                        "textile workshop",
                                    ],

                                    "heritage": [
                                        "historical site",
                                        "heritage site",
                                        "historic monument",
                                        "archaeological site",
                                        "royal palace",
                                        "ancient fort",
                                    ],

                                    "religious": [
                                        "religious site",
                                        "place of worship",
                                        "sacred site",
                                        "pilgrimage",
                                        "buddhist monastery",
                                        "hindu temple",
                                    ],

                                    "wildlife": [
                                        "wildlife habitat",
                                        "wildlife reserve",
                                        "wildlife conservation",
                                        "birdwatching",
                                        "bird watching",
                                        "jungle safari",
                                        "animal sanctuary",
                                    ],

                                    "scenic": [
                                        "panoramic view",
                                        "scenic view",
                                        "mountain view",
                                        "valley view",
                                        "sunrise view",
                                        "sunset view",
                                    ],

                                    "wellness": [
                                        "meditation retreat",
                                        "yoga retreat",
                                        "wellness retreat",
                                        "healing centre",
                                        "healing center",
                                        "hot spring",
                                        "spa treatment",
                                    ],
                                }

                                strong_terms = (
                                    strong_description_terms.get(
                                        interest,
                                        []
                                    )
                                )

                                if any(
                                    term in description
                                    for term in strong_terms
                                ):
                                    matched = True


                feature_values[
                    f"interest_{interest}"
                ].append(
                    1 if matched else 0
                )


        # Attach the freshly computed binary interest columns back onto self.attractions.
        feature_dataframe = pd.DataFrame(
            feature_values,
            index=self.attractions.index,
        )

        for column in interest_columns:

            if column in self.attractions.columns:

                self.attractions[column] = (
                    feature_dataframe[column].astype(int)
                )

            else:

                feature_dataframe[column] = (
                    feature_dataframe[column].astype(int)
                )

        base_columns = [
            column
            for column in self.attractions.columns
            if column not in interest_columns
        ]

        self.attractions = pd.concat(
            [
                self.attractions[base_columns],
                feature_dataframe[interest_columns],
            ],
            axis=1,
        )


    # Converts a list of user interest strings (e.g. ["nature", "hiking"]) into a binary query vector.
    # Input: list of interest names; Returns: 1D numpy float array of 1s and 0s aligned with interest_columns.
    def build_preference_vector(self, interests):

        preference_vector = np.zeros(
            len(self.interest_columns),
            dtype=float
        )

        if not interests:
            return preference_vector

        requested_interests = {
            str(interest).lower().strip()
            for interest in interests
        }

        # Mark 1.0 in every position whose interest name was selected by the traveler.
        for index, column in enumerate(
            self.interest_columns
        ):

            interest_name = column.replace(
                "interest_",
                ""
            )

            if interest_name in requested_interests:
                preference_vector[index] = 1.0

        return preference_vector


    # Calculates the fraction of requested user interests satisfied by a candidate attraction.
    # Inputs: attraction_vector and preference_vector; Returns: overlap ratio between 0.0 and 1.0.
    def calculate_interest_match(
        self,
        attraction_vector,
        preference_vector
    ):

        user_interests = np.sum(
            preference_vector
        )

        if user_interests == 0:
            return 0.0

        # Dot-product counts how many requested interests are present on this attraction.
        matched_interests = np.sum(
            attraction_vector * preference_vector
        )

        return float(
            matched_interests / user_interests
        )


    # Finds and scores the top-K tourist attractions matching the traveler's chosen interests.
    # Inputs: list of interests, top_k limit, and core_only flag (True restricts to core curated dataset).
    # Returns: sorted list of attraction dictionaries with matched interests and KNN scores.
    def recommend(
        self,
        interests,
        top_k=10,
        core_only=False,
    ):

        # Build the binary user preference vector; return empty if no valid interests were matched.
        preference_vector = (
            self.build_preference_vector(
                interests
            )
        )

        if np.sum(preference_vector) == 0:
            return []


        # Choose either the core curated KNN index or the full catalog KNN index.
        pool_size = self._core_count if core_only else len(self.attractions)
        active_knn = self.core_knn if core_only else self.knn

        candidate_count = min(
            max(top_k * 3, top_k),
            pool_size
        )


        # Query KNN for the closest attraction vectors using cosine distance.
        distances, indices = active_knn.kneighbors(
            preference_vector.reshape(1, -1),
            n_neighbors=candidate_count
        )


        recommendations = []


        # Score each candidate by combining direct interest overlap (70%) and cosine similarity (30%).
        for distance, index in zip(
            distances[0],
            indices[0]
        ):

            row = self.attractions.iloc[index]

            attraction_vector = self.X[index]


            knn_similarity = max(
                0.0,
                1.0 - float(distance)
            )

            interest_match = (
                self.calculate_interest_match(
                    attraction_vector,
                    preference_vector
                )
            )

            # Skip attractions that share zero overlap with the traveler's requested interests.
            if interest_match <= 0:
                continue


            # Record the human-readable names of the interests that matched for UI explanations.
            matched_interest_names = []

            for column_index, column in enumerate(
                self.interest_columns
            ):

                if (
                    attraction_vector[column_index] > 0
                    and preference_vector[column_index] > 0
                ):
                    matched_interest_names.append(
                        column.replace(
                            "interest_",
                            ""
                        )
                    )


            interest_count = int(
                np.sum(attraction_vector)
            )


            score = (
                0.70 * interest_match
                +
                0.30 * knn_similarity
            )


            recommendations.append({

                "attraction_id": row.get(
                    "attraction_id"
                ),

                "attraction_name": row.get(
                    "attraction_name"
                ),

                "destination_id": row.get(
                    "destination_id"
                ),

                "category": row.get(
                    "category"
                ),

                "description": row.get(
                    "description"
                ),

                "latitude": row.get(
                    "latitude"
                ),

                "longitude": row.get(
                    "longitude"
                ),

                "visit_duration_hours": row.get(
                    "visit_duration_hours",
                    0
                ),

                "matched_interests":
                    matched_interest_names,

                "interest_match":
                    interest_match,

                "knn_similarity":
                    knn_similarity,

                "score":
                    score,

                "interest_count":
                    interest_count,
            })


        # Sort candidate attractions highest-first by blended score, interest match, and KNN similarity.
        recommendations.sort(
            key=lambda item: (
                item["score"],
                item["interest_match"],
                item["knn_similarity"],
            ),
            reverse=True
        )


        return recommendations[:top_k]


# Standalone terminal test suite running multi-interest queries across all major travel themes.
if __name__ == "__main__":

    print("=" * 110)
    print("SMARTTRIP AI - KNN MULTI-INTEREST TEST")
    print("=" * 110)

    knn = AttractionKNN()

    test_cases = [
        ["nature", "scenic"],
        ["nature", "adventure"],
        ["culture", "heritage"],
        ["religious", "heritage"],
        ["wildlife", "nature"],
        ["food", "culture"],
        ["hiking", "nature"],
        ["adventure", "scenic"],
        ["culture", "religious"],
        ["nature", "wildlife"],
    ]

    for test_interests in test_cases:

        print("\n" + "=" * 110)
        print(
            f"INTERESTS: "
            f"{' + '.join(test_interests).upper()}"
        )
        print("=" * 110)

        results = knn.recommend(
            interests=test_interests,
            top_k=10,
        )

        if not results:
            print("NO MATCHES FOUND")
            continue

        for index, result in enumerate(
            results,
            start=1,
        ):

            print(
                f"\n{index}. "
                f"{result['attraction_name']}"
            )

            print(
                f"   Category           : "
                f"{result['category']}"
            )

            print(
                f"   Destination        : "
                f"{result['destination_id']}"
            )

            print(
                f"   Matched Interests  : "
                f"{result['matched_interests']}"
            )

            print(
                f"   Interest Count     : "
                f"{result['interest_count']}"
            )

            print(
                f"   Interest Match     : "
                f"{result['interest_match']:.4f}"
            )

            print(
                f"   KNN Similarity     : "
                f"{result['knn_similarity']:.4f}"
            )

            print(
                f"   Final KNN Score    : "
                f"{result['score']:.4f}"
            )

    print("\n" + "=" * 110)
    print("MULTI-INTEREST KNN TEST COMPLETE")
    print("=" * 110)
