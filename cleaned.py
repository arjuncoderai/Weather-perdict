
import pandas as pd

# Load dataset
df = pd.read_csv("data/weather_2023_to_today.csv")

# Convert date
df["date"] = pd.to_datetime(df["date"], errors="coerce")

# Remove duplicates
df = df.drop_duplicates(["state", "district", "date"])

# Weather columns
cols = [
    "mean_temperature_c", "max_temperature_c",
    "min_temperature_c", "humidity_percent",
    "rainfall_mm", "wind_speed_kmh"
]

# Convert to numeric
df[cols] = df[cols].apply(pd.to_numeric, errors="coerce")

# Remove missing values
df = df.dropna(subset=cols + ["date"])

# Remove invalid weather values
df = df[
    (df["humidity_percent"].between(0, 100)) &
    (df["rainfall_mm"] >= 0) &
    (df["wind_speed_kmh"] >= 0)
]

# Sort data
df = df.sort_values(["state", "district", "date"])

# Save cleaned dataset
df.to_csv("data/cleaned_weather.csv", index=False)

print("Cleaning completed!")
print("Total records:", len(df))
print("Total districts:", df[["state", "district"]].drop_duplicates().shape[0])
