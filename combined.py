
import pandas as pd

# Read North-East dataset
north_east = pd.read_csv(
    "data/north_east_district_weather_2023_2025.csv"
)

# Read North India dataset
north = pd.read_csv(
    "data/north_india_district_weather_2023_2025.csv"
)

# Read South India dataset
south = pd.read_csv(
    "data/south_india_district_weather_2023_2025.csv"
)

# Combine all three datasets
combined = pd.concat(
    [north_east, north, south],
    ignore_index=True
)

# Remove duplicate records
combined = combined.drop_duplicates(
    subset=["district", "state", "date"]
)

# Sort by state, district and date
combined = combined.sort_values(
    ["state", "district", "date"]
)

# Save final combined dataset
combined.to_csv(
    "data/combined_weather_2023_2025.csv",
    index=False
)

# Display results
print("Merging completed!")

print("Total records:", len(combined))

print(
    "Total districts:",
    combined[["district", "state"]].drop_duplicates().shape[0]
)

print("\nDistricts by state:")
print(combined.groupby("state")["district"].nunique())

print("\nRecords by state:")
print(combined.groupby("state").size())

print("\nFirst 5 rows:")
print(combined.head())
