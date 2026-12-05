
import streamlit as st
import pandas as pd
import joblib
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# Page settings
st.set_page_config(
    page_title="Weather Prediction",
    page_icon="🌤️",
    layout="wide"
)

st.title("🌤️ 7-Day Weather Prediction")
st.write("Predict weather using state and district.")

# Load model and data
saved = joblib.load("data/weather_model.pkl")

model = saved["model"]
targets = saved["target_columns"]
features = saved["feature_columns"]

df = pd.read_csv("data1/cleaned_india_weather.csv")
df["date"] = pd.to_datetime(df["date"])

# Select location
states = sorted(df["state"].dropna().unique())

state = st.selectbox("Select State", states)

districts = sorted(
    df[df["state"] == state]["district"].dropna().unique()
)

district = st.selectbox("Select District", districts)

if st.button("Predict Next 7 Days"):

    history = df[
        (df["state"] == state) &
        (df["district"] == district)
    ].sort_values("date").drop_duplicates("date").tail(7).copy()

    if len(history) < 7:
        st.error("Not enough historical data!")

    else:

        expected = pd.date_range(
            end=history["date"].iloc[-1],
            periods=7
        )

        if not history["date"].reset_index(drop=True).equals(
            pd.Series(expected)
        ):
            st.error("Latest 7 days are not consecutive.")

        else:

            forecasts = []

            for _ in range(7):

                next_date = (
                    history["date"].iloc[-1]
                    + pd.Timedelta(days=1)
                )

                row = {
                    "state": state,
                    "district": district,
                    "month": next_date.month,
                    "day_of_year": next_date.dayofyear
                }

                for col in targets:
                    row[f"{col}_lag_0"] = history[col].iloc[-1]
                    row[f"{col}_lag_1"] = history[col].iloc[-2]
                    row[f"{col}_lag_6"] = history[col].iloc[-7]

                X = pd.DataFrame([row])[features]

                prediction = model.predict(X)[0]

                weather = dict(zip(targets, prediction))

                weather["rainfall_mm"] = max(
                    0, weather["rainfall_mm"]
                )

                weather["humidity_percent"] = min(
                    100, max(0, weather["humidity_percent"])
                )

                forecasts.append({
                    "Date": next_date,
                    "Mean Temperature (°C)": weather["mean_temperature_c"],
                    "Maximum Temperature (°C)": weather["max_temperature_c"],
                    "Minimum Temperature (°C)": weather["min_temperature_c"],
                    "Humidity (%)": weather["humidity_percent"],
                    "Rainfall (mm)": weather["rainfall_mm"],
                    "Wind Speed (km/h)": weather["wind_speed_kmh"]
                })

                new_row = {
                    "date": next_date,
                    "state": state,
                    "district": district,
                    **weather
                }

                history = pd.concat(
                    [history, pd.DataFrame([new_row])],
                    ignore_index=True
                )

            result = pd.DataFrame(forecasts)

            st.success(
                f"7-day prediction for {district}, {state}"
            )

            # Prediction table
            st.subheader("Weather Prediction Table")

            display_result = result.copy()
            display_result["Date"] = display_result["Date"].dt.strftime("%Y-%m-%d")

            st.dataframe(
                display_result.round(2),
                use_container_width=True,
                hide_index=True
            )

            # Prepare graph
            st.subheader("Weather Forecast Graphs")

            fig, axes = plt.subplots(
                2, 2, figsize=(15, 9)
            )

            fig.suptitle(
                f"7-Day Weather Forecast - {district}, {state}",
                fontsize=17,
                fontweight="bold"
            )

            dates = result["Date"]

            # Graph 1: Temperature
            ax = axes[0, 0]

            ax.plot(
                dates,
                result["Mean Temperature (°C)"],
                marker="o",
                label="Mean Temperature"
            )

            ax.plot(
                dates,
                result["Maximum Temperature (°C)"],
                marker="o",
                label="Maximum Temperature"
            )

            ax.plot(
                dates,
                result["Minimum Temperature (°C)"],
                marker="o",
                label="Minimum Temperature"
            )

            ax.set_title("Temperature Forecast")
            ax.set_ylabel("Temperature (°C)")
            ax.legend(fontsize=8)
            ax.grid(alpha=0.3)

            # Graph 2: Humidity
            ax = axes[0, 1]

            ax.plot(
                dates,
                result["Humidity (%)"],
                marker="o"
            )

            ax.set_title("Humidity Forecast")
            ax.set_ylabel("Humidity (%)")
            ax.set_ylim(0, 100)
            ax.grid(alpha=0.3)

            # Graph 3: Rainfall
            ax = axes[1, 0]

            ax.bar(
                dates,
                result["Rainfall (mm)"]
            )

            ax.set_title("Rainfall Forecast")
            ax.set_ylabel("Rainfall (mm)")
            ax.grid(axis="y", alpha=0.3)

            # Graph 4: Wind Speed
            ax = axes[1, 1]

            ax.plot(
                dates,
                result["Wind Speed (km/h)"],
                marker="o"
            )

            ax.set_title("Wind Speed Forecast")
            ax.set_ylabel("Wind Speed (km/h)")
            ax.grid(alpha=0.3)

            # Format all date axes
            for ax in axes.flat:
                ax.xaxis.set_major_formatter(
                    mdates.DateFormatter("%d %b")
                )
                ax.tick_params(axis="x", rotation=30)

            plt.tight_layout(rect=[0, 0, 1, 0.95])

            st.pyplot(fig, use_container_width=True)

            plt.close(fig)

            # Download predictions
            csv = result.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                "Download Weather Predictions",
                data=csv,
                file_name="7_day_weather_forecast.csv",
                mime="text/csv"
            )
