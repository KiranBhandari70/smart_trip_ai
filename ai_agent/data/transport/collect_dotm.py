# Data collection script that scrapes official public bus fare tables from Nepal's Department of Transport Management (DoTM).
# It downloads the DoTM web page, extracts embedded passenger route data, and saves a clean raw CSV file for Smart Trip AI.

import re
import requests
import pandas as pd
from pathlib import Path
from datetime import date


# Define folder paths and make sure the raw transport directory exists before saving files.
BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

# Official DoTM URL that publishes inter-district public passenger fare rates across Nepal.
URL = "https://dotm.gov.np/pages/find-rental-rates/"

# Standard browser User-Agent header so the DoTM server accepts our HTTP GET request normally.
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/154.0 Safari/537.36"
    )
}


# Fetches the DoTM fare page, parses all passenger bus route records, saves them to CSV, and returns the DataFrame.
def collect_passenger_data():

    # Download the HTML page from DoTM with a 30-second timeout and raise an error if the request fails.
    print("Fetching official DoTM page...")

    response = requests.get(
        URL,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()

    html = response.text

    # Search the HTML script block for the embedded JavaScript passengerData array.
    match = re.search(
        r"var\s+passengerData\s*=\s*\[(.*?)\];",
        html,
        re.DOTALL
    )

    # Stop with a clear error if the website layout changed and passengerData is missing.
    if not match:
        raise RuntimeError(
            "Could not find passengerData in DoTM page."
        )

    passenger_data = match.group(1)

    # Compile a regular expression to capture route ID, origin, destination, route path, distance, and four fare tiers.
    pattern = re.compile(
        r'\{'
        r'id\s*:\s*(\d+),'
        r'origin\s*:\s*"([^"]*)",'
        r'destination\s*:\s*"([^"]*)",'
        r'route\s*:\s*"([^"]*)",'
        r'distance\s*:\s*"([^"]*)",'
        r'oldfare\s*:\s*"([^"]*)",'
        r'normalfare\s*:\s*"([^"]*)",'
        r'deluxefare\s*:\s*"([^"]*)",'
        r'superdeluxefare\s*:\s*"([^"]*)",?'
        r'\}',
        re.DOTALL
    )

    # Extract all matching route objects from the JavaScript array text.
    matches = pattern.findall(passenger_data)

    print(f"Official passenger routes found: {len(matches)}")

    if not matches:
        raise RuntimeError(
            "Passenger data found but records could not be parsed."
        )

    # Convert each extracted tuple of strings into a typed dictionary with numbers and collection metadata.
    rows = []

    for record in matches:

        (
            route_id,
            origin,
            destination,
            route,
            distance,
            old_fare,
            normal_fare,
            deluxe_fare,
            super_deluxe_fare,
        ) = record

        rows.append({
            "dotm_route_id": int(route_id),
            "origin": origin.strip(),
            "destination": destination.strip(),
            "route": route.strip(),
            "distance_km": float(distance),
            "old_fare_npr": float(old_fare),
            "normal_fare_npr": float(normal_fare),
            "deluxe_fare_npr": float(deluxe_fare),
            "super_deluxe_fare_npr": float(
                super_deluxe_fare
            ),
            "source": URL,
            "collected_date": str(date.today()),
        })

    # Build a DataFrame, remove any duplicate route IDs, and sort routes in ascending ID order.
    df = pd.DataFrame(rows)

    df = df.drop_duplicates(
        subset=["dotm_route_id"]
    )

    df = df.sort_values(
        "dotm_route_id"
    )

    # Write the collected raw transport dataset to CSV in the raw folder.
    output = RAW_DIR / "dotm_passenger_fares_raw.csv"

    df.to_csv(
        output,
        index=False,
        encoding="utf-8"
    )

    # Print a summary report along with sample rows from the start and end of the dataset.
    print("\n" + "=" * 70)
    print("DoTM PASSENGER FARE DATA COLLECTED")
    print("=" * 70)

    print(f"Records : {len(df)}")
    print(f"Columns : {len(df.columns)}")
    print(f"Saved   : {output}")

    print("\nFirst 10 records:")
    print(
        df.head(10).to_string(index=False)
    )

    print("\nLast 5 records:")
    print(
        df.tail(5).to_string(index=False)
    )

    return df


# Execute the DoTM scraper directly when this file is run as a standalone script.
if __name__ == "__main__":
    collect_passenger_data()
