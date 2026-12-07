import requests

url = "https://api.open-meteo.com/v1/forecast"

params = {
    "latitude": 30.72986,
    "longitude": 78.44342,
    "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
}

r = requests.get(url, params=params)

if r.status_code == 200:
    print("Weather API Working!")
    print(r.json()["current"])
else:
    print("API Failed:", r.status_code)