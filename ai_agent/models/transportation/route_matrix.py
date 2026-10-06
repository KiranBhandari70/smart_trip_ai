from pathlib import Path
from typing import Optional

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[2]

TRANSPORT_FILE = (
    BASE_DIR
    / "data"
    / "transport"
    / "transport.csv"
)


class RouteMatrix:
    """
    Searchable route matrix built from the official
    DoTM passenger transportation dataset.

    No transport records are created here.
    Every route comes directly from transport.csv.
    """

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

    def __init__(
        self,
        transport_file: Path = TRANSPORT_FILE,
    ):
        self.transport_file = Path(transport_file)

        if not self.transport_file.exists():
            raise FileNotFoundError(
                f"Transport dataset not found:\n"
                f"{self.transport_file}"
            )

        self.data = self._load_data()

        self._matrix = self._build_matrix()

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def _load_data(self) -> pd.DataFrame:

        df = pd.read_csv(
            self.transport_file
        )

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

    # ------------------------------------------------------------------
    # Matrix construction
    # ------------------------------------------------------------------

    def _build_matrix(self) -> dict:

        matrix = {}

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

    # ------------------------------------------------------------------
    # Normalization
    # ------------------------------------------------------------------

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

    # ------------------------------------------------------------------
    # Route lookup
    # ------------------------------------------------------------------

    def get_route(
        self,
        origin: str,
        destination: str,
    ) -> Optional[dict]:
        """
        Return the official DoTM route between origin
        and destination.

        Returns None when no direct route exists.
        """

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

        return dict(route)

    # ------------------------------------------------------------------
    # Reverse lookup
    # ------------------------------------------------------------------

    def get_reverse_route(
        self,
        origin: str,
        destination: str,
    ) -> Optional[dict]:
        """
        Look for the reverse direction.

        Example:
            Kathmandu -> Pokhara

        if unavailable, checks:
            Pokhara -> Kathmandu
        """

        return self.get_route(
            destination,
            origin,
        )

    # ------------------------------------------------------------------
    # Routes from origin
    # ------------------------------------------------------------------

    def get_routes_from(
        self,
        origin: str,
    ) -> pd.DataFrame:
        """
        Return every official DoTM route departing
        from the specified origin.
        """

        origin_key = self._normalize(origin)

        mask = (
            self.data["origin"]
            .map(self._normalize)
            == origin_key
        )

        return (
            self.data.loc[mask]
            .reset_index(drop=True)
        )

    # ------------------------------------------------------------------
    # Routes to destination
    # ------------------------------------------------------------------

    def get_routes_to(
        self,
        destination: str,
    ) -> pd.DataFrame:
        """
        Return every official DoTM route arriving
        at the specified destination.
        """

        destination_key = self._normalize(
            destination
        )

        mask = (
            self.data["destination"]
            .map(self._normalize)
            == destination_key
        )

        return (
            self.data.loc[mask]
            .reset_index(drop=True)
        )

    # ------------------------------------------------------------------
    # All destinations from origin
    # ------------------------------------------------------------------

    def get_destinations(
        self,
        origin: str,
    ) -> list[str]:
        """
        Return destinations reachable directly from
        an origin according to DoTM data.
        """

        routes = self.get_routes_from(origin)

        return (
            routes["destination"]
            .drop_duplicates()
            .tolist()
        )

    # ------------------------------------------------------------------
    # All origins
    # ------------------------------------------------------------------

    def get_origins(self) -> list[str]:

        return (
            self.data["origin"]
            .drop_duplicates()
            .tolist()
        )

    # ------------------------------------------------------------------
    # All destinations
    # ------------------------------------------------------------------

    def get_all_destinations(self) -> list[str]:

        return (
            self.data["destination"]
            .drop_duplicates()
            .tolist()
        )

    # ------------------------------------------------------------------
    # Direct route check
    # ------------------------------------------------------------------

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

    # ------------------------------------------------------------------
    # Matrix statistics
    # ------------------------------------------------------------------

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


# ----------------------------------------------------------------------
# Manual test
# ----------------------------------------------------------------------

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

    # --------------------------------------------------------------
    # Test a real route from the dataset
    # --------------------------------------------------------------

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

    # --------------------------------------------------------------
    # Test routes from Kathmandu
    # --------------------------------------------------------------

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

    # --------------------------------------------------------------
    # Test direct route
    # --------------------------------------------------------------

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