# Official DoTM bus route lookup table (RouteMatrix) for Smart Trip AI.
# Loads Nepal Department of Transport Management (DoTM) routes from CSV and builds
# a fast dictionary lookup table of distances and official bus fares between cities.
# Used by BeamSearch and transport services to find direct and connecting bus legs.

from pathlib import Path
from typing import Optional

import pandas as pd


# Locate the ai_agent root folder and the official transport CSV dataset path.
BASE_DIR = Path(__file__).resolve().parents[2]

TRANSPORT_FILE = (
    BASE_DIR
    / "data"
    / "transport"
    / "transport.csv"
)


# Stores and queries the origin-to-destination bus route and fare matrix.
# Loads the validated transport CSV once and answers fast route lookups by city names.
class RouteMatrix:

    # Columns that must exist in transport.csv so fare and distance lookups never fail.
    REQUIRED_COLUMNS = [
        "dotm_route_id",
        "transport_type",
        "source_type",
        "origin",
        "destination",
        "route",
        "distance_km",
        "old_fare_npr",
        "normal_fare_npr",
        "deluxe_fare_npr",
        "super_deluxe_fare_npr",
        "minimum_fare_npr",
        "source",
        "collected_date",
    ]

    # Initializes the RouteMatrix by checking the CSV file, loading rows, and indexing routes.
    # Input: optional transport_file path pointing to the DoTM routes CSV.
    def __init__(
        self,
        transport_file: Path = TRANSPORT_FILE,
    ):
        self.transport_file = Path(transport_file)

        # Raise an error immediately if the transport dataset file is missing on disk.
        if not self.transport_file.exists():
            raise FileNotFoundError(
                f"Transport dataset not found:\n"
                f"{self.transport_file}"
            )

        # Load the cleaned DataFrame and build the nested origin->destination lookup dictionary.
        self.data = self._load_data()

        self._matrix = self._build_matrix()


    # Reads the transport CSV, checks that all required columns exist, and trims city names.
    # Returns: a cleaned pandas DataFrame of official bus routes.
    def _load_data(self) -> pd.DataFrame:

        df = pd.read_csv(
            self.transport_file
        )

        # Verify every expected fare and route metadata column is present in the CSV.
        missing = [
            column
            for column in self.REQUIRED_COLUMNS
            if column not in df.columns
        ]

        if missing:
            raise ValueError(
                "Transport dataset is missing columns:\n"
                + "\n".join(missing)
            )

        # Copy data and strip extra spaces from origin and destination strings.
        df = df.copy()

        df["origin"] = (
            df["origin"]
            .astype(str)
            .str.strip()
        )

        df["destination"] = (
            df["destination"]
            .astype(str)
            .str.strip()
        )

        return df


    # Builds a two-level dictionary matrix[origin][destination] for instant O(1) route lookup.
    # Returns: nested dictionary mapping normalized origin and destination names to route info.
    def _build_matrix(self) -> dict:

        matrix = {}

        # Loop through every route row and store its dictionary under normalized city keys.
        for _, row in self.data.iterrows():

            origin_key = self._normalize(
                row["origin"]
            )

            destination_key = self._normalize(
                row["destination"]
            )

            if origin_key not in matrix:
                matrix[origin_key] = {}

            matrix[origin_key][destination_key] = (
                row.to_dict()
            )

        return matrix


    # Cleans a city name by lowercasing it and collapsing extra spaces for case-insensitive matching.
    # Input: raw location string; Returns: normalized lowercase string.
    @staticmethod
    def _normalize(value: str) -> str:

        return (
            " ".join(
                str(value)
                .strip()
                .lower()
                .split()
            )
        )


    # Looks up a direct route from origin to destination in the prebuilt matrix.
    # Inputs: origin city name and destination city name.
    # Returns: copy of the route dictionary if found, or None if no direct route exists.
    def get_route(
        self,
        origin: str,
        destination: str,
    ) -> Optional[dict]:

        # Normalize both city names before searching the lookup dictionary.
        origin_key = self._normalize(origin)
        destination_key = self._normalize(destination)

        route = self._matrix.get(
            origin_key,
            {}
        ).get(
            destination_key
        )

        if route is None:
            return None

        # Return a shallow copy so callers cannot accidentally mutate internal matrix data.
        return dict(route)


    # Checks for a route listed in the opposite direction (destination to origin).
    # Useful when the dataset records A->B and a traveler wants to travel B->A on the same road.
    # Inputs: origin and destination strings; Returns: route dictionary or None.
    def get_reverse_route(
        self,
        origin: str,
        destination: str,
    ) -> Optional[dict]:

        return self.get_route(
            destination,
            origin,
        )


    # Finds all outgoing bus routes starting from a given origin city.
    # Input: origin city string; Returns: filtered DataFrame of all routes leaving that city.
    def get_routes_from(
        self,
        origin: str,
    ) -> pd.DataFrame:

        origin_key = self._normalize(origin)

        # Match rows whose normalized origin equals the requested starting city.
        mask = (
            self.data["origin"]
            .map(self._normalize)
            == origin_key
        )

        return (
            self.data.loc[mask]
            .reset_index(drop=True)
        )


    # Finds all incoming bus routes arriving at a given destination city.
    # Input: destination city string; Returns: filtered DataFrame of routes ending there.
    def get_routes_to(
        self,
        destination: str,
    ) -> pd.DataFrame:

        destination_key = self._normalize(
            destination
        )

        # Match rows whose normalized destination equals the requested arrival city.
        mask = (
            self.data["destination"]
            .map(self._normalize)
            == destination_key
        )

        return (
            self.data.loc[mask]
            .reset_index(drop=True)
        )


    # Lists all unique destination cities directly reachable from the given origin.
    # Input: origin city string; Returns: list of unique destination city names.
    def get_destinations(
        self,
        origin: str,
    ) -> list[str]:

        routes = self.get_routes_from(origin)

        return (
            routes["destination"]
            .drop_duplicates()
            .tolist()
        )


    # Lists every unique origin city available in the transport dataset.
    # Returns: list of unique origin city strings.
    def get_origins(self) -> list[str]:

        return (
            self.data["origin"]
            .drop_duplicates()
            .tolist()
        )


    # Lists every unique destination city available in the transport dataset.
    # Returns: list of unique destination city strings.
    def get_all_destinations(self) -> list[str]:

        return (
            self.data["destination"]
            .drop_duplicates()
            .tolist()
        )


    # Checks whether a direct route exists from origin to destination.
    # Inputs: origin and destination city names; Returns: True if found, False otherwise.
    def has_route(
        self,
        origin: str,
        destination: str,
    ) -> bool:

        return (
            self.get_route(
                origin,
                destination,
            )
            is not None
        )


    # Computes high-level summary numbers about the loaded DoTM route table.
    # Returns: dictionary with total routes, unique cities, and min/max route distances.
    def statistics(self) -> dict:

        return {
            "total_routes": len(self.data),
            "unique_origins": self.data[
                "origin"
            ].nunique(),
            "unique_destinations": self.data[
                "destination"
            ].nunique(),
            "minimum_distance_km": float(
                self.data["distance_km"].min()
            ),
            "maximum_distance_km": float(
                self.data["distance_km"].max()
            ),
        }


# Standalone terminal test script to inspect route statistics and sample lookups.
if __name__ == "__main__":

    print("=" * 80)
    print("SMARTTRIP AI - DOTM ROUTE MATRIX")
    print("=" * 80)

    matrix = RouteMatrix()

    stats = matrix.statistics()

    print("\nMATRIX STATISTICS")
    print("-" * 80)

    for key, value in stats.items():
        print(f"{key}: {value}")


    route = matrix.get_route(
        "Kakadbhitta",
        "Pokhara",
    )

    print("\nKAKADB HITTA -> POKHARA")
    print("-" * 80)

    if route:
        print(
            f"Route ID       : "
            f"{route['dotm_route_id']}"
        )
        print(
            f"Origin         : "
            f"{route['origin']}"
        )
        print(
            f"Destination    : "
            f"{route['destination']}"
        )
        print(
            f"Distance       : "
            f"{route['distance_km']} km"
        )
        print(
            f"Normal fare    : "
            f"NPR {route['normal_fare_npr']}"
        )
        print(
            f"Deluxe fare    : "
            f"NPR {route['deluxe_fare_npr']}"
        )
        print(
            f"Super deluxe   : "
            f"NPR {route['super_deluxe_fare_npr']}"
        )

    else:
        print("Direct route not found.")


    kathmandu_routes = matrix.get_routes_from(
        "Kathmandu"
    )

    print("\nROUTES FROM KATHMANDU")
    print("-" * 80)

    print(
        kathmandu_routes[
            [
                "origin",
                "destination",
                "distance_km",
                "normal_fare_npr",
                "deluxe_fare_npr",
                "super_deluxe_fare_npr",
            ]
        ]
        .head(10)
        .to_string(index=False)
    )


    print("\nDIRECT ROUTE CHECK")
    print("-" * 80)

    print(
        "Kakadbhitta -> Pokhara:",
        matrix.has_route(
            "Kakadbhitta",
            "Pokhara",
        ),
    )

    print(
        "Unknown -> Unknown:",
        matrix.has_route(
            "Unknown",
            "Unknown",
        ),
    )

    print("\n" + "=" * 80)
    print("ROUTE MATRIX READY")
    print("=" * 80)
