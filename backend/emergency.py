import httpx
import math
from routing import get_route, _haversine_km

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
OVERPASS_HEADERS = {
    "User-Agent": "RadWandern/1.0 (contact: wolfalx@gmx.de)",
    "Content-Type": "application/x-www-form-urlencoded",
}

SAFETY_MARGIN_MIN = 30


async def get_emergency_plan(lat: float, lon: float,
                              start_lat: float, start_lon: float,
                              storm_eta_min: int) -> dict:
    return_route = await get_route(lat, lon, start_lat, start_lon, mode="hike", roundtrip=False)
    shelter = await find_nearest_shelter(lat, lon)
    shelter_route = None
    if shelter:
        shelter_route = await get_route(lat, lon, shelter["lat"], shelter["lon"], mode="hike", roundtrip=False)

    return {
        "return_route":  return_route,
        "shelter":       shelter,
        "shelter_route": shelter_route,
        "recommendation": _make_recommendation(return_route, shelter_route, shelter, storm_eta_min),
    }


async def find_nearest_shelter(lat: float, lon: float, radius_m: int = 5000) -> dict | None:
    query = f"""
[out:json][timeout:20];
(
  node["tourism"="alpine_hut"](around:{radius_m},{lat},{lon});
  node["amenity"="shelter"](around:{radius_m},{lat},{lon});
  node["building"="hut"](around:{radius_m},{lat},{lon});
  node["tourism"="camp_site"](around:{radius_m},{lat},{lon});
);
out 20;
"""
    async with httpx.AsyncClient(timeout=25) as client:
        from urllib.parse import urlencode
        resp = await client.post(OVERPASS_URL, content=urlencode({"data": query}), headers=OVERPASS_HEADERS)
        resp.raise_for_status()
        data = resp.json()

    nearest = None
    nearest_dist = float("inf")
    for el in data.get("elements", []):
        el_lat = el.get("lat")
        el_lon = el.get("lon")
        if not el_lat or not el_lon:
            continue
        tags = el.get("tags", {})
        name = tags.get("name", "").strip()
        if not name:
            continue
        dist = _haversine_km(lat, lon, el_lat, el_lon)
        if dist < nearest_dist:
            nearest_dist = dist
            nearest = {
                "name": name,
                "lat": el_lat,
                "lon": el_lon,
                "dist_km": round(dist, 1),
                "phone":   tags.get("phone") or tags.get("contact:phone"),
                "website": tags.get("website") or tags.get("contact:website"),
            }
    return nearest


def _make_recommendation(return_route, shelter_route, shelter, storm_eta_min: int) -> dict:
    return_min  = return_route["duration_min"]  if return_route  else None
    shelter_min = shelter_route["duration_min"] if shelter_route else None

    if return_min is None:
        if shelter_min is not None:
            return {
                "level": "critical", "icon": "⛺", "action": "shelter",
                "text": f"Route zum Startpunkt konnte nicht berechnet werden. "
                        f"Suche Schutz in {shelter['name']} — {shelter_min} min Fußweg.",
            }
        return {"level": "critical", "icon": "⚠️", "action": "none",
                "text": "Suche sofort Schutz! Keine Route berechenbar."}

    if return_min + SAFETY_MARGIN_MIN <= storm_eta_min:
        base = f"Du schaffst es sicher zurück! (~{return_min} min, Sturm in ~{storm_eta_min} min)"
        if shelter_min and shelter_min < return_min * 0.4:
            return {"level": "safe", "icon": "✅", "action": "return",
                    "text": f"{base} — Alternativ: {shelter['name']} schon in {shelter_min} min erreichbar."}
        return {"level": "safe", "icon": "✅", "action": "return", "text": base + "."}

    if return_min <= storm_eta_min:
        if shelter_min is not None:
            return {
                "level": "warning", "icon": "⚠️", "action": "shelter",
                "text": f"Rückkehr wäre knapp ({return_min} min, Sturm in ~{storm_eta_min} min). "
                        f"Ich empfehle sicherheitshalber {shelter['name']} — nur {shelter_min} min entfernt.",
            }
        return {"level": "warning", "icon": "⚠️", "action": "return",
                "text": f"Rückkehr ist knapp ({return_min} min, Sturm in ~{storm_eta_min} min). Direkt los!"}

    if shelter_min is not None:
        return {
            "level": "critical", "icon": "⛺", "action": "shelter",
            "text": f"Rückkehr nicht rechtzeitig möglich ({return_min} min, Sturm in ~{storm_eta_min} min). "
                    f"Sofort zu {shelter['name']} — nur {shelter_min} min Fußweg!",
        }
    return {
        "level": "critical", "icon": "🚨", "action": "none",
        "text": f"Sturm in ~{storm_eta_min} min — Rückkehr zu langsam ({return_min} min). Sofort Schutz suchen!",
    }
