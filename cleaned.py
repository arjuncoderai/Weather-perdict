import pandas as pd

# Load dataset
df = pd.read_csv("data1/final_india_weather_2023_2026.csv")

# Convert date
df["date"] = pd.to_datetime(df["date"], errors="coerce")

# Remove duplicates
df = df.drop_duplicates(subset=["state", "district", "date"])

# Convert weather columns to numeric
cols = [
    "mean_temperature_c", "max_temperature_c",
    "min_temperature_c", "humidity_percent",
    "rainfall_mm", "wind_speed_kmh"
]

df[cols] = df[cols].apply(pd.to_numeric, errors="coerce")

# Remove rows with missing values
df = df.dropna()

# Sort data
df = df.sort_values(["state", "district", "date"])

# Save cleaned data
df.to_csv("data1/cleaned_india_weather.csv", index=False)

print("Cleaning completed!")
print("Total records:", len(df))