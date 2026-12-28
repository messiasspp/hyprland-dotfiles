#!/usr/bin/env bash
# Fetches current weather from wttr.in and outputs Waybar JSON.

data=$(curl -sf --max-time 6 "https://wttr.in/?format=j1" 2>/dev/null || true)

python3 - "$data" <<'PY'
import json, sys

raw = sys.argv[1]
if not raw.strip():
    print(json.dumps({"text": ""}))
    raise SystemExit(0)

try:
    payload = json.loads(raw)
    cur = payload["current_condition"][0]
    area = payload.get("nearest_area", [{}])[0].get("areaName", [{}])[0].get("value", "Local")
    code = str(cur.get("weatherCode", ""))
    temp = cur.get("temp_C", "?")
    feels = cur.get("FeelsLikeC", "?")
    hum = cur.get("humidity", "?")
    wind = cur.get("windspeedKmph", "?")
    desc = cur.get("weatherDesc", [{}])[0].get("value", "").strip()

    icons = {
        "113": "󰖙",  # Clear/Sunny
        "116": "󰖕",  # Partly cloudy
        "119": "󰖐",  # Cloudy
        "122": "󰖐",  # Overcast
        "143": "󰖑",  # Mist
        "248": "󰖑",  # Fog
        "260": "󰖑",  # Freezing fog
        "176": "󰖗",  # Patchy rain
        "263": "󰖗",  # Patchy light drizzle
        "266": "󰖗",  # Light drizzle
        "293": "󰖗",  # Patchy light rain
        "296": "󰖗",  # Light rain
        "299": "󰖖",  # Moderate rain at times
        "302": "󰖖",  # Moderate rain
        "305": "󰖖",  # Heavy rain at times
        "308": "󰖖",  # Heavy rain
        "353": "󰖗",  # Light rain shower
        "356": "󰖖",  # Moderate/heavy rain shower
        "359": "󰖖",  # Torrential rain shower
        "200": "󰖓",  # Thundery outbreaks
        "386": "󰖓",  # Light rain with thunder
        "389": "󰖓",  # Heavy rain with thunder
        "179": "󰖘",  # Patchy snow
        "227": "󰖘",  # Blowing snow
        "230": "󰖘",  # Blizzard
        "323": "󰖘",  # Patchy light snow
        "326": "󰖘",  # Light snow
        "329": "󰖘",  # Patchy moderate snow
        "332": "󰖘",  # Moderate snow
        "335": "󰖘",  # Patchy heavy snow
        "338": "󰖘",  # Heavy snow
        "368": "󰖘",  # Light snow shower
        "371": "󰖘",  # Heavy snow shower
    }
    icon = icons.get(code, "󰖐")

    print(json.dumps({
        "text": f"{icon} {temp}°C",
        "tooltip": f"{area}: {desc}\nFeels like: {feels}°C\nHumidity: {hum}%\nWind: {wind} km/h",
    }))
except Exception:
    print(json.dumps({"text": ""}))
PY
