
import pandas as pd
import requests
import time
from pathlib import Path
from tqdm import tqdm

Path("data").mkdir(exist_ok=True)

input_file = "data/north_south_india_districts.csv"
output = "data/districts_with_coordinates.csv"

url = "https://geocoding-api.open-meteo.com/v1/search"

# Load existing coordinate file or create a new one
if Path(output).exists():
    df = pd.read_csv(output)
else:
    df = pd.read_csv(input_file)
    df["latitude"] = None
    df["longitude"] = None

# Get missing coordinates only
for i, row in tqdm(df.iterrows(), total=len(df)):

    if pd.notna(row["latitude"]) and pd.notna(row["longitude"]):
        continue

    try:
        r = requests.get(url, params={
            "name": row["district"],
            "count": 10,
            "countryCode": "IN"
        }, timeout=60)

        r.raise_for_status()
        places = r.json().get("results", [])

        for p in places:
            if p.get("admin1", "").strip().lower() == str(row["state"]).strip().lower():

                df.loc[i, "latitude"] = p["latitude"]
                df.loc[i, "longitude"] = p["longitude"]
                print("Found:", row["district"])
                break

    except Exception as e:
        print("Error:", row["district"], e)

    df.to_csv(output, index=False)
    time.sleep(0.5)

print("Coordinates completed!")
