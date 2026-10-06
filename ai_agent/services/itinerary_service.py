from typing import Optional

from models.transportation.beam_search import BeamSearch
from services.transportation_service import TransportationService


class ItineraryService:
    """
    Main service responsible for constructing a Smart Trip itinerary.

    Transportation is obtained from the official DoTM fare dataset
    through TransportationService.
    """

    def __init__(
        self,
        transport_service: Optional[TransportationService] = None,
    ):
        self.transport_service = transport_service or TransportationService()

    # ------------------------------------------------------------------
    # TRANSPORTATION
    # ------------------------------------------------------------------

    def get_transportation(
        self,
        origin: str,
        destination: str,
        top_k: int = 3,
        fare_type: str = "normal",
    ):
        """
        Get real transportation routes between two locations.

        Data source:
            Official Department of Transport Management (DoTM)
            passenger fare dataset.
        """

        return self.transport_service.recommend(
            origin=origin,
            destination=destination,
            top_k=top_k,
            fare_type=fare_type,
        )

    def get_best_transportation(
    self,
    origin: str,
    destination: str,
    fare_type: str = "normal",
    ):
        """
        Return the best available transportation route.

        TransportationService.best() currently uses its configured
        fare type, so fare_type is retained here for itinerary-level
        compatibility.
        """

        return self.transport_service.best(
            origin=origin,
            destination=destination,
        )

    def get_direct_transportation(
        self,
        origin: str,
        destination: str,
        fare_type: str = "normal",
    ):
        """
        Return a direct DoTM route if one exists.
        """

        return self.transport_service.direct(
            origin=origin,
            destination=destination,
            fare_type=fare_type,
        )

    # ------------------------------------------------------------------
    # TRANSPORTATION FOR ITINERARY
    # ------------------------------------------------------------------

    def add_transportation(
        self,
        itinerary: dict,
        origin: str,
        destination: str,
        fare_type: str = "normal",
    ):
        """
        Add transportation information to an itinerary dictionary.
        """

        transport = self.get_best_transportation(
            origin=origin,
            destination=destination,
            fare_type=fare_type,
        )

        if transport is None:
            return itinerary

        if "transportation" not in itinerary:
            itinerary["transportation"] = []

        itinerary["transportation"].append(transport)

        current_cost = itinerary.get(
            "total_transport_cost_npr",
            0.0,
        )

        itinerary["total_transport_cost_npr"] = (
            current_cost
            + transport["total_fare_npr"]
        )

        return itinerary

    # ------------------------------------------------------------------
    # COMPLETE TRANSPORT CHAIN
    # ------------------------------------------------------------------

    def build_transport_chain(
        self,
        locations: list[str],
        fare_type: str = "normal",
    ):
        """
        Build transportation between consecutive itinerary locations.

        Example:

            Kathmandu
                ↓
            Pokhara
                ↓
            Sarangkot

        Each connection is obtained from the real DoTM route dataset.
        """

        routes = []

        for i in range(len(locations) - 1):

            origin = locations[i]
            destination = locations[i + 1]

            route = self.get_best_transportation(
                origin=origin,
                destination=destination,
                fare_type=fare_type,
            )

            if route is None:
                continue

            routes.append(route)

        return routes

    # ------------------------------------------------------------------
    # ITINERARY COST
    # ------------------------------------------------------------------

    def calculate_transport_cost(
        self,
        routes: list[dict],
    ) -> float:
        """
        Calculate total transportation cost.
        """

        return sum(
            float(route.get("total_fare_npr", 0))
            for route in routes
        )

    # ------------------------------------------------------------------
    # SIMPLE ITINERARY CREATION
    # ------------------------------------------------------------------

    def create_basic_itinerary(
        self,
        origin: str,
        destination: str,
        duration_days: int,
        travelers: int = 1,
        budget_npr: float = 0.0,
        fare_type: str = "normal",
    ):
        """
        Create the initial itinerary structure.

        At this stage transportation is integrated.
        Attraction, accommodation, food, scheduling and
        budget optimization will be added by their respective modules.
        """

        itinerary = {
            "origin": origin,
            "destination": destination,
            "duration_days": duration_days,
            "travelers": travelers,
            "budget_npr": budget_npr,
            "transportation": [],
            "days": [],
            "total_transport_cost_npr": 0.0,
            "total_accommodation_cost_npr": 0.0,
            "total_food_cost_npr": 0.0,
            "total_activity_cost_npr": 0.0,
            "total_cost_npr": 0.0,
        }

        route = self.get_best_transportation(
            origin=origin,
            destination=destination,
            fare_type=fare_type,
        )

        if route is not None:
            itinerary["transportation"].append(route)

            itinerary["total_transport_cost_npr"] = (
                route["total_fare_npr"] * travelers
            )

        return itinerary


# ----------------------------------------------------------------------
# MANUAL TEST
# ----------------------------------------------------------------------

if __name__ == "__main__":

    print("=" * 80)
    print("SMARTTRIP AI - ITINERARY SERVICE")
    print("=" * 80)

    service = ItineraryService()

    print("\nTesting:")
    print("Kakadbhitta -> Pokhara")
    print("-" * 80)

    itinerary = service.create_basic_itinerary(
        origin="Kakadbhitta",
        destination="Pokhara",
        duration_days=3,
        travelers=2,
        budget_npr=30000,
        fare_type="normal",
    )

    print("\nITINERARY")
    print("-" * 80)

    print(f"Origin       : {itinerary['origin']}")
    print(f"Destination  : {itinerary['destination']}")
    print(f"Duration     : {itinerary['duration_days']} days")
    print(f"Travelers    : {itinerary['travelers']}")
    print(f"Budget       : NPR {itinerary['budget_npr']:,.2f}")

    print("\nTRANSPORTATION")
    print("-" * 80)

    for route in itinerary["transportation"]:

        print(
            f"{route['origin']} -> "
            f"{route['destination']}"
        )

        print(
            f"Distance     : "
            f"{route['total_distance_km']} km"
        )

        print(
            f"Fare/person  : "
            f"NPR {route['total_fare_npr']:,.2f}"
        )

        print(
            f"Travelers    : "
            f"{itinerary['travelers']}"
        )

        print(
            f"Total fare   : "
            f"NPR {itinerary['total_transport_cost_npr']:,.2f}"
        )

    print("\n" + "=" * 80)
    print("ITINERARY SERVICE TEST COMPLETE")
    print("=" * 80)