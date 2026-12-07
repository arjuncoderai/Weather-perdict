
import pandas as pd
import requests
from tqdm import tqdm
import time

file = "data/weather_2023_to_today.csv"
df = pd.read_csv("data/districts_with_coordinates.csv")
old = pd.read_csv(file)
old["date"] = pd.to_datetime(old["date"]).dt.strftime("%Y-%m-%d")

for _, row in tqdm(df.iterrows(), total=len(df)):
    d, s = row["district"], row["state"]

    existing = set(old[(old.district == d) & (old.state == s)]["date"])
    dates = set(pd.date_range("2023-01-01", "2026-12-06").strftime("%Y-%m-%d"))
    missing = dates - existing

    if not missing or pd.isna(row["latitude"]) or pd.isna(row["longitude"]):
        continue

    try:
        r = requests.get(
            "https://archive-api.open-meteo.com/v1/archive",
            params={
                "latitude": row["latitude"],
                "longitude": row["longitude"],
                "start_date": min(missing),
                "end_date": max(missing),
                "daily": "temperature_2m_mean,temperature_2m_max,temperature_2m_min,relative_humidity_2m_mean,precipitation_sum,wind_speed_10m_mean",
                "timezone": "Asia/Kolkata"
            },
            timeout=120
        )

        if r.status_code == 429:
            print("Skipped:", d)
            continue

        r.raise_for_status()
        w = pd.DataFrame(r.json()["daily"])

        w = w.rename(columns={
            "time": "date",
            "temperature_2m_mean": "mean_temperature_c",
            "temperature_2m_max": "max_temperature_c",
            "temperature_2m_min": "min_temperature_c",
            "relative_humidity_2m_mean": "humidity_percent",
            "precipitation_sum": "rainfall_mm",
            "wind_speed_10m_mean": "wind_speed_kmh"
        })

        w["date"] = pd.to_datetime(w["date"]).dt.strftime("%Y-%m-%d")
        w = w[w["date"].isin(missing)]

        if not w.empty:
            w["district"], w["state"] = d, s
            w["latitude"], w["longitude"] = row["latitude"], row["longitude"]
            w.to_csv(file, mode="a", header=False, index=False)
            old = pd.concat([old, w], ignore_index=True)
            print("Saved:", d)

        time.sleep(3)

    except Exception as e:
        print("Skipped:", d, e)

print("Done!")
