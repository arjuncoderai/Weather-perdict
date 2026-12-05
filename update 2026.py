
import pandas as pd
import requests
import time
from datetime import date, timedelta

# File paths
FILE = "data1/final_india_weather_2023_2026.csv"

START_DATE = "2026-01-01"
END_DATE = "2026-11-30"

API = "https://historical-forecast-api.open-meteo.com/v1/forecast"

# Load existing dataset
df = pd.read_csv(FILE)
df["date"] = pd.to_datetime(df["date"])

# Get unique districts
districts = df[[
    "state", "district", "latitude", "longitude"
]].drop_duplicates(subset=["state", "district"])

for i, row in districts.iterrows():

    state = row["state"]
    district = row["district"]
    lat = row["latitude"]
    lon = row["longitude"]

    print(f"\nUpdating: {district}, {state}")

    # Find last available date for this district
    old = df[
        (df["state"] == state) &
        (df["district"] == district)
    ]

    last_date = old["date"].max().date()

    start = max(
        last_date + timedelta(days=1),
        date.fromisoformat(START_DATE)
    )

    if start > date.fromisoformat(END_DATE):
        print("Already updated.")
        continue

    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start.isoformat(),
        "end_date": END_DATE,
        "hourly": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "precipitation,"
            "wind_speed_10m"
        ),
        "timezone": "auto"
    }

    # Retry API requests
    for attempt in range(5):
        try:
            response = requests.get(
                API, params=params, timeout=60
            )

            response.raise_for_status()
            data = response.json()

            hourly = pd.DataFrame(data["hourly"])
            hourly["date"] = pd.to_datetime(
                hourly["time"]
            ).dt.date

            # Convert hourly data into daily data
            daily = hourly.groupby("date").agg({
                "temperature_2m": ["mean", "max", "min"],
                "relative_humidity_2m": "mean",
                "precipitation": "sum",
                "wind_speed_10m": "max"
            })

            daily.columns = [
                "mean_temperature_c",
                "max_temperature_c",
                "min_temperature_c",
                "humidity_percent",
                "rainfall_mm",
                "wind_speed_kmh"
            ]

            daily = daily.reset_index()
            daily["date"] = pd.to_datetime(daily["date"])

            daily["state"] = state
            daily["district"] = district
            daily["latitude"] = lat
            daily["longitude"] = lon

            # Keep expected dataset columns
            daily = daily[[
                "date",
                "mean_temperature_c",
                "max_temperature_c",
                "min_temperature_c",
                "humidity_percent",
                "rainfall_mm",
                "wind_speed_kmh",
                "district",
                "state",
                "latitude",
                "longitude"
            ]]

            # Remove duplicate records
            df = pd.concat(
                [df, daily], ignore_index=True
            )

            df = df.drop_duplicates(
                subset=["state", "district", "date"],
                keep="last"
            )

            df = df.sort_values(
                ["state", "district", "date"]
            )

            # Save after every district
            df.to_csv(FILE, index=False)

            print(f"Saved {len(daily)} daily records.")
            break

        except Exception as e:
            print(f"Attempt {attempt + 1} failed: {e}")

            if attempt == 4:
                print("Skipping this district. Retry later.")

            time.sleep(10 * (attempt + 1))

    time.sleep(2)

print("\n2026 UPDATE COMPLETED!")
print("Latest date:", df["date"].max())
print("Total records:", len(df))
