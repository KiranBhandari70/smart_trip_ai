import re
import requests
import pandas as pd
from pathlib import Path
from datetime import date


BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

URL = "https://dotm.gov.np/pages/find-rental-rates/"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/154.0 Safari/537.36"
    )
}


def collect_passenger_data():

    print("Fetching official DoTM page...")

    response = requests.get(
        URL,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()

    html = response.text

    # Find passengerData array
    match = re.search(
        r"var\s+passengerData\s*=\s*\[(.*?)\];",
        html,
        re.DOTALL
    )

    if not match:
        raise RuntimeError(
            "Could not find passengerData in DoTM page."
        )

    passenger_data = match.group(1)

    # Extract individual objects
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

    matches = pattern.findall(passenger_data)

    print(f"Official passenger routes found: {len(matches)}")

    if not matches:
        raise RuntimeError(
            "Passenger data found but records could not be parsed."
        )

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

    df = pd.DataFrame(rows)

    # Remove duplicate IDs if the website ever contains duplicates
    df = df.drop_duplicates(
        subset=["dotm_route_id"]
    )

    # Sort by official route ID
    df = df.sort_values(
        "dotm_route_id"
    )

    output = RAW_DIR / "dotm_passenger_fares_raw.csv"

    df.to_csv(
        output,
        index=False,
        encoding="utf-8"
    )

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


if __name__ == "__main__":
    collect_passenger_data()