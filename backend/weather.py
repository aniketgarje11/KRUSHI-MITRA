import json
import urllib.parse
import urllib.request

GEO = "https://geocoding-api.open-meteo.com/v1/search"
API = "https://api.open-meteo.com/v1/forecast"
CODES = {0:"Clear sky",1:"Mainly clear",2:"Partly cloudy",3:"Overcast",45:"Fog",51:"Drizzle",53:"Drizzle",55:"Drizzle",61:"Slight rain",63:"Moderate rain",65:"Heavy rain",80:"Rain showers",81:"Rain showers",82:"Heavy rain showers",95:"Thunderstorm",96:"Thunderstorm",99:"Thunderstorm"}

def get_weather(location):
    params = {"name": location, "count": 1, "language": "en", "format": "json", "countryCode": "IN"}
    with urllib.request.urlopen(GEO + "?" + urllib.parse.urlencode(params), timeout=12) as response:
        geo = json.loads(response.read().decode("utf-8"))
    if not geo.get("results"):
        return {"success": False, "message": "Location could not be found."}
    place = geo["results"][0]
    params = {"latitude": place["latitude"], "longitude": place["longitude"], "current": "temperature_2m,relative_humidity_2m,precipitation,rain,weather_code,wind_speed_10m", "daily": "weather_code,temperature_2m_max,temperature_2m_min,rain_sum,precipitation_probability_max,wind_speed_10m_max", "forecast_days": 7, "timezone": "auto"}
    with urllib.request.urlopen(API + "?" + urllib.parse.urlencode(params), timeout=15) as response:
        data = json.loads(response.read().decode("utf-8"))
    current, daily = data["current"], data["daily"]
    describe = lambda code: CODES.get(code, "Unknown")
    forecast = [{"date": daily["time"][i], "max_temperature": daily["temperature_2m_max"][i], "min_temperature": daily["temperature_2m_min"][i], "rain": daily["rain_sum"][i], "rain_probability": daily["precipitation_probability_max"][i], "wind_speed": daily["wind_speed_10m_max"][i], "condition": describe(daily["weather_code"][i])} for i in range(len(daily["time"]))]
    alerts = []
    if daily["precipitation_probability_max"][0] >= 60: alerts.append({"type":"rain", "message":"Rain probability is high. Review irrigation before watering."})
    if daily["rain_sum"][0] >= 10: alerts.append({"type":"rain", "message":"Significant rainfall is expected. Check field drainage."})
    if current["temperature_2m"] >= 35: alerts.append({"type":"heat", "message":"High temperature detected. Monitor crop water stress."})
    if current["wind_speed_10m"] >= 30: alerts.append({"type":"wind", "message":"Strong winds are possible. Check crop support."})
    if not alerts: alerts.append({"type":"normal", "message":"No major weather-based alert was detected."})
    return {"success":True, "location":{"name":place.get("name"), "state":place.get("admin1")}, "current_weather":{"temperature":current["temperature_2m"], "humidity":current["relative_humidity_2m"], "rain":current["rain"], "wind_speed":current["wind_speed_10m"], "condition":describe(current["weather_code"])}, "forecast":forecast, "alerts":alerts}
