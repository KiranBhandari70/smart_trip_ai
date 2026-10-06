import pandas as pd
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

RAW_FILE = (
    BASE_DIR
    / "data"
    / "transport"
    / "raw"
    / "dotm_passenger_fares_raw.csv"
)

OUTPUT_DIR = (
    BASE_DIR
    / "data"
    / "transport"
)

OUTPUT_FILE = OUTPUT_DIR / "transport.csv"


REQUIRED_COLUMNS = [
    "dotm_route_id",
    "origin",
    "destination",
    "route",
    "distance_km",
    "old_fare_npr",
    "normal_fare_npr",
    "deluxe_fare_npr",
    "super_deluxe_fare_npr",
    "source",
    "collected_date",
]


def clean_transport_data():

    print("=" * 80)
    print("SMARTTRIP AI - TRANSPORT DATA CLEANING")
    print("=" * 80)

    if not RAW_FILE.exists():
        raise FileNotFoundError(
            f"Raw DoTM dataset not found:\n{RAW_FILE}"
        )

    print(f"\nLoading:")
    print(RAW_FILE)

    df = pd.read_csv(RAW_FILE)

    print(f"Raw records: {len(df)}")

    # ---------------------------------------------------------
    # 1. Validate required columns
    # ---------------------------------------------------------

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            "Missing required columns:\n"
            + "\n".join(missing_columns)
        )

    # Keep only the expected columns
    df = df[REQUIRED_COLUMNS].copy()

    # ---------------------------------------------------------
    # 2. Clean text fields
    # ---------------------------------------------------------

    text_columns = [
        "origin",
        "destination",
        "route",
        "source",
        "collected_date",
    ]

    for column in text_columns:
        df[column] = (
            df[column]
            .astype(str)
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
        )

    # ---------------------------------------------------------
    # 3. Convert numeric fields
    # ---------------------------------------------------------

    numeric_columns = [
        "dotm_route_id",
        "distance_km",
        "old_fare_npr",
        "normal_fare_npr",
        "deluxe_fare_npr",
        "super_deluxe_fare_npr",
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # ---------------------------------------------------------
    # 4. Remove invalid route IDs
    # ---------------------------------------------------------

    before = len(df)

    df = df.dropna(
        subset=["dotm_route_id"]
    )

    print(
        f"Invalid route IDs removed: "
        f"{before - len(df)}"
    )

    df["dotm_route_id"] = (
        df["dotm_route_id"]
        .astype(int)
    )

    # ---------------------------------------------------------
    # 5. Remove records without route information
    # ---------------------------------------------------------

    before = len(df)

    df = df.dropna(
        subset=[
            "origin",
            "destination",
            "distance_km",
        ]
    )

    df = df[
        (df["origin"] != "")
        & (df["destination"] != "")
    ]

    print(
        f"Invalid route records removed: "
        f"{before - len(df)}"
    )

    # ---------------------------------------------------------
    # 6. Validate distance
    # ---------------------------------------------------------

    before = len(df)

    df = df[
        df["distance_km"] > 0
    ]

    print(
        f"Invalid distances removed: "
        f"{before - len(df)}"
    )

    # ---------------------------------------------------------
    # 7. Validate fares
    # ---------------------------------------------------------

    fare_columns = [
        "old_fare_npr",
        "normal_fare_npr",
        "deluxe_fare_npr",
        "super_deluxe_fare_npr",
    ]

    for column in fare_columns:

        invalid_count = (
            df[column].notna()
            & (df[column] < 0)
        ).sum()

        if invalid_count > 0:

            print(
                f"Invalid values in {column}: "
                f"{invalid_count}"
            )

            df.loc[
                df[column] < 0,
                column
            ] = pd.NA

    # ---------------------------------------------------------
    # 8. Remove duplicate route IDs
    # ---------------------------------------------------------

    before = len(df)

    df = df.drop_duplicates(
        subset=["dotm_route_id"],
        keep="first"
    )

    print(
        f"Duplicate routes removed: "
        f"{before - len(df)}"
    )

    # ---------------------------------------------------------
    # 9. Add transport metadata
    # ---------------------------------------------------------

    df["transport_type"] = "bus"

    df["source_type"] = (
        "dotm_official_fare"
    )

    # ---------------------------------------------------------
    # 10. Calculate minimum available fare
    # ---------------------------------------------------------

    df["minimum_fare_npr"] = (
        df[fare_columns]
        .min(axis=1)
    )

    # ---------------------------------------------------------
    # 11. Sort routes
    # ---------------------------------------------------------

    df = df.sort_values(
        by=[
            "origin",
            "destination",
            "distance_km",
        ]
    )

    # ---------------------------------------------------------
    # 12. Final column order
    # ---------------------------------------------------------

    final_columns = [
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

    df = df[final_columns]

    # ---------------------------------------------------------
    # 13. Save
    # ---------------------------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8"
    )

    # ---------------------------------------------------------
    # 14. Validation report
    # ---------------------------------------------------------

    print("\n" + "=" * 80)
    print("TRANSPORT DATA VALIDATION")
    print("=" * 80)

    print(f"Final records       : {len(df)}")
    print(f"Final columns       : {len(df.columns)}")
    print(f"Unique origins      : {df['origin'].nunique()}")
    print(f"Unique destinations : {df['destination'].nunique()}")

    print(
        f"Distance range      : "
        f"{df['distance_km'].min():.2f} - "
        f"{df['distance_km'].max():.2f} km"
    )

    print(
        f"Minimum fare range  : "
        f"NPR {df['minimum_fare_npr'].min():.2f} - "
        f"NPR {df['minimum_fare_npr'].max():.2f}"
    )

    print("\nMissing values:")
    print(
        df.isna()
        .sum()
        .to_string()
    )

    print("\nSample routes:")
    print(
        df[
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

    print("\nSaved:")
    print(OUTPUT_FILE)

    print("\n" + "=" * 80)
    print("TRANSPORT DATA CLEANING COMPLETE")
    print("=" * 80)

    return df


if __name__ == "__main__":
    clean_transport_data()