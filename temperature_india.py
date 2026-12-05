
import pandas as pd
import requests
import time
from pathlib import Path
from tqdm import tqdm

# 1. Settings
Path("data").mkdir(exist_ok=True)

start_date = "2023-01-01"
end_date = "2026-11-26"

geo_url = "https://geocoding-api.open-meteo.com/v1/search"
weather_url = "https://archive-api.open-meteo.com/v1/archive"


output = "data/south_india_district_weather_2023_2025.csv"

# output = "data/india_district_temperature_2021_2025.csv"

# 2. Read district file
df = pd.read_csv("data/lgd_districts.csv", dtype=str)

districts = df[["district_name_english", "state_name_english"]].copy()
districts.columns = ["district", "state"]
districts = districts.dropna().drop_duplicates()

# North Indian states and Union Territories
# South Indian states
south_states = [
    "Andhra Pardesh",
    "Karnataka",
    "Kerala",
    "Tamil Nadu",
    "Telangana"
]

# Filter only South Indian states
districts = districts[
    districts["state"].isin(south_states)
].copy()

print("Total South Indian districts:", len(districts))
print(districts["state"].value_counts())
# 3. Find already collected districts
completed = set()

if Path(output).exists():
    old = pd.read_csv(output, usecols=["district", "state"])
    completed = set(zip(old["district"], old["state"]))

failed = []

# 4. Collect data
for _, row in tqdm(districts.iterrows(), total=len(districts)):

    district = row["district"]
    state = row["state"]

    if (district, state) in completed:
        continue

    print("\nCollecting:", district, state)

    try:
        # Find coordinates
        geo_params = {
            "name": district,
            "count": 10,
            "countryCode": "IN",
            "format": "json"
        }

        geo = None

        for attempt in range(3):
            try:
                response = requests.get(geo_url, params=geo_params, timeout=60)
                response.raise_for_status()
                geo = response.json()
                break
            except requests.exceptions.RequestException:
                time.sleep(3)

        if not geo:
            raise Exception("Geocoding API failed")

        latitude = None
        longitude = None

        for place in geo.get("results", []):
            if str(place.get("admin1", "")).strip().lower() == state.strip().lower():
                latitude = place["latitude"]
                longitude = place["longitude"]
                break

        if latitude is None:
            raise Exception("Coordinates not found")

        # Download temperature
        weather_params = {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": start_date,
            "end_date": end_date,
            "daily": "temperature_2m_mean,temperature_2m_max,temperature_2m_min,relative_humidity_2m_mean,rain_sum,wind_speed_10m_mean",
            "timezone": "Asia/Kolkata"
        }

        weather_data = None

        for attempt in range(3):
            try:
                response = requests.get(weather_url, params=weather_params, timeout=60)
                response.raise_for_status()
                weather_data = response.json()
                break
            except requests.exceptions.RequestException:
                time.sleep(3)

        if not weather_data or not weather_data.get("daily"):
            raise Exception("Weather API failed")

        # Create dataframe
        weather = pd.DataFrame(weather_data["daily"])

        weather = weather.rename(columns={
            "time": "date",
            "temperature_2m_mean": "mean_temperature_c",
            "temperature_2m_max": "max_temperature_c",
            "temperature_2m_min": "min_temperature_c",
            "relative_humidity_2m_mean": "humidity_percent",
            "rain_sum": "rainfall_mm",
            "wind_speed_10m_mean": "wind_speed_kmh"
        })

        weather["district"] = district
        weather["state"] = state
        weather["latitude"] = latitude
        weather["longitude"] = longitude

        # Save immediately
        weather.to_csv(
            output,
            mode="a",
            header=not Path(output).exists(),
            index=False
        )

        completed.add((district, state))
        print("Saved successfully!")

    except Exception as error:
        failed.append([district, state, str(error)])
        print("Failed:", error)

    time.sleep(1)

# 5. Save failed districts
if failed:
    pd.DataFrame(
        failed, columns=["district", "state", "reason"]
    ).to_csv("data/failed_districts.csv", index=False)

# 6. Final result
if Path(output).exists():
    result = pd.read_csv(output)
    print("\nTotal records:", len(result))
    print("Total districts:", result[["district", "state"]].drop_duplicates().shape[0])

print("Collection finished!")

