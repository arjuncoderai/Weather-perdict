
import pandas as pd
import numpy as np
import joblib

from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

# 1. Load dataset
df = pd.read_csv("data1/cleaned_india_weather.csv")

targets = [
    "mean_temperature_c", "max_temperature_c",
    "min_temperature_c", "humidity_percent",
    "rainfall_mm", "wind_speed_kmh"
]

df["date"] = pd.to_datetime(df["date"])

for col in targets:
    df[col] = pd.to_numeric(df[col], errors="coerce")  

df = df.sort_values(["state", "district", "date"])
g = df.groupby(["state", "district"])

# 2. Create features and next-day targets
features = []

for col in targets:
    for lag in [0, 1, 6]:
        name = f"{col}_lag_{lag}"
        df[name] = df[col] if lag == 0 else g[col].shift(lag)
        features.append(name)

    df[f"target_{col}"] = g[col].shift(-1)

df["prev_date"] = g["date"].shift(1)
df["prev_date_6"] = g["date"].shift(6)
df["next_date"] = g["date"].shift(-1)

df["month"] = df["next_date"].dt.month
df["day_of_year"] = df["next_date"].dt.dayofyear

features += ["month", "day_of_year"]
categories = ["state", "district"]
all_features = features + categories
target_features = [f"target_{c}" for c in targets]

# 3. Keep consecutive dates
valid = (
    ((df["date"] - df["prev_date"]).dt.days == 1) &
    ((df["date"] - df["prev_date_6"]).dt.days == 6) &
    ((df["next_date"] - df["date"]).dt.days == 1)
)

df = df[valid].dropna(
    subset=all_features + target_features
).copy()

# 4. Chronological train-test split
train = df[df["next_date"] < "2026-11-01"]
test = df[
    (df["next_date"] >= "2026-11-01") &
    (df["next_date"] < "2026-11-29")
]

print("Training records:", len(train))
print("Testing records:", len(test))

if train.empty or test.empty:
    raise ValueError("Training or testing data is empty.")

# 5. Create model
def create_model():
    return Pipeline([
        ("encoder", ColumnTransformer([
            ("cat", OneHotEncoder(handle_unknown="ignore"), categories)
        ], remainder="passthrough")),
        ("rf", RandomForestRegressor(
            n_estimators=10,
            max_depth=8,
            min_samples_leaf=10,
            max_features=0.7,
            random_state=42,
            n_jobs=-1
        ))
    ])

# 6. Train evaluation model
model = create_model()
model.fit(train[all_features], train[target_features])

# 7. Check prediction accuracy
predictions = model.predict(test[all_features])

print("\n========== PREDICTION ACCURACY ==========")

for i, col in enumerate(targets):
    actual = test[target_features[i]].values
    predicted = predictions[:, i]

    accuracy = np.mean(
        np.abs(actual - predicted) <= 2
    ) * 100

    print(f"{col}: {accuracy:.2f}%")

# 8. Train final model using all available data
print("\nTraining final model using all data...")

final_model = create_model()
final_model.fit(df[all_features], df[target_features])

# 9. Save model
joblib.dump({
    "model": final_model,
    "target_columns": targets,
    "feature_columns": all_features,
    "category_columns": categories
}, "data/weather_model.pkl")

print("\nFinal model saved successfully!")
