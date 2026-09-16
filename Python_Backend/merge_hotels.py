import re
import pandas as pd
from pymongo import UpdateOne
from db import accommodations

# ----------------------------
# Normalize Hotel Name
# ----------------------------
def normalize(name):
    if not isinstance(name, str):
        return ""

    name = name.lower()

    remove_words = [
        "hotel",
        "resort",
        "guest house",
        "guesthouse",
        "guesthouse & lodge",
        "lodge",
        "homestay",
        "hostel",
        "inn",
        "motel",
        "villa",
        "apartments",
        "apartment",
        "&",
        "-"
    ]

    for word in remove_words:
        name = name.replace(word, "")

    name = re.sub(r'[^a-z0-9]', '', name)

    return name.strip()


print("Loading OSM accommodations...")

osm_hotels = list(accommodations.find({}))

osm_lookup = {}

for hotel in osm_hotels:
    key = normalize(hotel.get("name", ""))

    if key:
        osm_lookup[key] = hotel

print(f"Loaded {len(osm_lookup)} OSM hotels")

print("Loading TBO Nepal Hotels...")

df = pd.read_csv(
    "nepal_hotels.csv",
    encoding="latin1",
    low_memory=False
)

df.columns = df.columns.str.strip()

operations = []
matched = 0

for _, row in df.iterrows():

    key = normalize(row["HotelName"])

    if key in osm_lookup:

        osm = osm_lookup[key]

        matched += 1

        operations.append(
            UpdateOne(
                {"_id": osm["_id"]},
                {
                    "$set": {
                        "hotelDetails.hotelCode": row["HotelCode"],
                        "hotelDetails.hotelRating": row["HotelRating"],
                        "hotelDetails.description": row["Description"],
                        "hotelDetails.facilities": row["HotelFacilities"],
                        "hotelDetails.website": row["HotelWebsiteUrl"],
                        "hotelDetails.phone": row["PhoneNumber"],
                        "hotelDetails.faxNumber": row["FaxNumber"],
                        "hotelDetails.address": row["Address"],
                        "hotelDetails.city": row["cityName"],
                        "hotelDetails.pinCode": row["PinCode"],
                        "hotelDetails.nearbyAttractions": row["Attractions"]
                    }
                }
            )
        )

print(f"Matched {matched} hotels")

if operations:
    result = accommodations.bulk_write(operations)

    print("Modified :", result.modified_count)

print("Done ✅")