import httpx
from datetime import datetime
from zoneinfo import ZoneInfo

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

WMO_CODES = {
    0:  ("Klar", "☀️"),              1:  ("Überwiegend klar", "🌤️"),
    2:  ("Teilweise bewölkt", "⛅"),   3:  ("Bewölkt", "☁️"),
    45: ("Nebel", "🌫️"),             48: ("Raureif-Nebel", "🌫️"),
    51: ("Nieselregen", "🌦️"),       53: ("Nieselregen", "🌦️"),
    55: ("Starker Nieselregen", "🌧️"), 61: ("Leichter Regen", "🌧️"),
    63: ("Regen", "🌧️"),             65: ("Starker Regen", "🌧️"),
    71: ("Leichter Schnee", "🌨️"),   73: ("Schnee", "🌨️"),
    75: ("Starker Schnee", "❄️"),     80: ("Regenschauer", "🌦️"),
    81: ("Regenschauer", "🌧️"),      82: ("Starke Schauer", "⛈️"),
    95: ("Gewitter", "⛈️"),          96: ("Gewitter + Hagel", "⛈️"),
    99: ("Schweres Gewitter", "⛈️"),
}

STORM_CODES = {82, 95, 96, 99}
RAIN_CODES  = {61, 63, 65, 80, 81, 82, 95, 96, 99}


async def get_weather(lat: float, lon: float) -> dict:
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "weathercode,temperature_2m_max,temperature_2m_min,precipitation_sum,windspeed_10m_max",
        "hourly": "weathercode,temperature_2m,precipitation_probability,windspeed_10m",
        "forecast_days": 3,
        "timezone": "Europe/Berlin",
    }
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(OPEN_METEO_URL, params=params)
        resp.raise_for_status()
        data = resp.json()

    daily  = data["daily"]
    hourly = data["hourly"]

    days = []
    for i in range(3):
        code = daily["weathercode"][i]
        desc, icon = WMO_CODES.get(code, ("Unbekannt", "❓"))
        days.append({
            "date": daily["time"][i],
            "icon": icon,
            "description": desc,
            "temp_max": round(daily["temperature_2m_max"][i]),
            "temp_min": round(daily["temperature_2m_min"][i]),
            "precipitation_mm": daily["precipitation_sum"][i],
            "wind_kmh": round(daily["windspeed_10m_max"][i]),
            "good_for_activity": _is_good(code, daily["precipitation_sum"][i], daily["windspeed_10m_max"][i]),
        })

    tz = ZoneInfo("Europe/Berlin")
    now = datetime.now(tz)
    now_str = now.strftime("%Y-%m-%dT%H:00")

    next_hours = []
    found = False
    count = 0
    for i, t in enumerate(hourly["time"]):
        if not found and t >= now_str:
            found = True
        if found and count < 12:
            code = hourly["weathercode"][i]
            desc, icon = WMO_CODES.get(code, ("Unbekannt", "❓"))
            next_hours.append({
                "time": t,
                "hour": t[11:16],
                "icon": icon,
                "description": desc,
                "temp": round(hourly["temperature_2m"][i]),
                "precip_prob": hourly["precipitation_probability"][i],
                "wind_kmh": round(hourly["windspeed_10m"][i]),
                "wmo_code": code,
            })
            count += 1

    return {
        "days": days,
        "next_hours": next_hours,
        "storm_warning": _check_storm_warning(next_hours),
    }


def _check_storm_warning(next_hours: list) -> dict | None:
    if not next_hours:
        return None
    check = next_hours[:6]

    for i, h in enumerate(check):
        if h["wmo_code"] in STORM_CODES:
            return {
                "level": "critical",
                "icon": "⛈️",
                "title": "Gewitterwarnung!",
                "message": f"Gewitter erwartet ab {h['hour']} Uhr",
                "eta_min": (i + 1) * 60,
            }

    for i, h in enumerate(check[:3]):
        if h.get("precip_prob", 0) > 70 and h["wmo_code"] in RAIN_CODES:
            return {
                "level": "warning",
                "icon": "🌧️",
                "title": "Regenwarnung",
                "message": f"Starker Regen ab {h['hour']} Uhr ({h['precip_prob']}%)",
                "eta_min": (i + 1) * 60,
            }

    for i, h in enumerate(check):
        if h.get("wind_kmh", 0) > 50:
            return {
                "level": "warning",
                "icon": "💨",
                "title": "Sturmwarnung",
                "message": f"Starker Wind {h['wind_kmh']} km/h ab {h['hour']} Uhr",
                "eta_min": (i + 1) * 60,
            }

    return None


def _is_good(wmo_code: int, precip_mm: float, wind_kmh: float) -> bool:
    bad_codes = {55, 61, 63, 65, 71, 73, 75, 80, 81, 82, 95, 96, 99}
    return wmo_code not in bad_codes and precip_mm < 3 and wind_kmh < 40
