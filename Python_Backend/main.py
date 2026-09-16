from pymongo import UpdateOne
from extractors.place_extractor import PlaceExtractor

from db import (
    destinations,
    accommodations,
    restaurants,
    attractions,
    transport,
    airports,
    hospitals,
    banks,
    pharmacies,
    atms,
    fuel_stations,
    police,
    public_toilets,
    currency_exchange,
    tourism_information,
    activities,
    natural_features,
    religious_places,
    historic_places,
)

# ==========================================
# Categories to Import
# ==========================================
IMPORTS = [
    {
        "name": "Historic Places",
        "collection": historic_places,
        "key": "historic",
        "values": [
            "castle",
            "fort",
            "memorial",
            "monument",
            "archaeological_site",
            "ruins",
            "battlefield",
            "heritage_site",
            "historical_building",
            "historical_site",
            "historical_monument",
            "historical_landmark",
            "historical_town",
        ]
    }
]
# ==========================================
# Import Loop
# ==========================================

for item in IMPORTS:

    print(f"\n📥 Importing {item['name']}...")

    extractor = PlaceExtractor(
        key=item["key"],
        values=item["values"]
    )

    extractor.apply_file(
        "data/nepal_latest.osm.pbf",
        locations=True
    )

    print(f"Found {len(extractor.places)} places")

    operations = []

    for place in extractor.places:

        operations.append(
            UpdateOne(
                {"osmId": place["osmId"]},
                {"$set": place},
                upsert=True
            )
        )

    if operations:
        result = item["collection"].bulk_write(operations)

        print(f"Inserted : {result.upserted_count}")
        print(f"Updated  : {result.modified_count}")

print("\n🎉 All imports completed successfully.")