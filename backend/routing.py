import httpx
import math
import random

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
OVERPASS_HEADERS = {
    "User-Agent": "RadWandern/1.0 (contact: wolfalx@gmx.de)",
    "Content-Type": "application/x-www-form-urlencoded",
}
BROUTER_URL = "https://brouter.de/brouter"

BIKE_PROFILE = "safety"
HIKE_PROFILE = "trekking"
BIKE_SPEED_KMH = 15.0
HIKE_SPEED_KMH = 4.5


async def find_destinations(lat: float, lon: float, min_km: float, max_km: float, mode: str = "bike") -> list[dict]:
    max_m = int(max_km * 1000)
    if mode == "hike":
        query = f"""
[out:json][timeout:55];
(
  node["natural"="peak"](around:{max_m},{lat},{lon});
  node["tourism"="viewpoint"](around:{max_m},{lat},{lon});
  node["natural"="water"]["water"="lake"](around:{max_m},{lat},{lon});
  node["tourism"="alpine_hut"](around:{max_m},{lat},{lon});
  node["amenity"="shelter"](around:{max_m},{lat},{lon});
  node["tourism"="picnic_site"](around:{max_m},{lat},{lon});
  node["natural"="saddle"](around:{max_m},{lat},{lon});
);
out 60;
"""
    else:
        query = f"""
[out:json][timeout:55];
(
  node["natural"="peak"](around:{max_m},{lat},{lon});
  node["tourism"="viewpoint"](around:{max_m},{lat},{lon});
  node["natural"="water"]["water"="lake"](around:{max_m},{lat},{lon});
  node["amenity"="biergarten"](around:{max_m},{lat},{lon});
  node["historic"="castle"](around:{max_m},{lat},{lon});
  node["historic"="ruins"](around:{max_m},{lat},{lon});
  node["tourism"="picnic_site"](around:{max_m},{lat},{lon});
);
out 50;
"""

    async with httpx.AsyncClient(timeout=60) as client:
        from urllib.parse import urlencode
        resp = await client.post(OVERPASS_URL, content=urlencode({"data": query}), headers=OVERPASS_HEADERS)
        resp.raise_for_status()
        data = resp.json()

    destinations = []
    for el in data.get("elements", []):
        el_lat = el.get("lat")
        el_lon = el.get("lon")
        if not el_lat or not el_lon:
            continue
        dist = _haversine_km(lat, lon, el_lat, el_lon)
        if dist < min_km:
            continue
        tags = el.get("tags", {})
        name = tags.get("name", "").strip()
        if not name:
            continue
        website = tags.get("website") or tags.get("contact:website") or tags.get("url")
        description = tags.get("description") or tags.get("note")
        destinations.append({
            "name": name,
            "lat": el_lat,
            "lon": el_lon,
            "dist_km": round(dist, 1),
            "type": _type_label(tags),
            "website": website,
            "description": description,
        })
    return destinations


async def get_route(from_lat: float, from_lon: float, to_lat: float, to_lon: float,
                    mode: str = "bike", roundtrip: bool = True) -> dict | None:
    profile = HIKE_PROFILE if mode == "hike" else BIKE_PROFILE
    speed = HIKE_SPEED_KMH if mode == "hike" else BIKE_SPEED_KMH
    if roundtrip:
        lonlats = f"{from_lon},{from_lat}|{to_lon},{to_lat}|{from_lon},{from_lat}"
    else:
        lonlats = f"{from_lon},{from_lat}|{to_lon},{to_lat}"
    params = {
        "lonlats": lonlats,
        "profile": profile,
        "alternativeidx": "1",
        "format": "geojson",
    }
    async with httpx.AsyncClient(timeout=30) as client:
        try:
            resp = await client.get(BROUTER_URL, params=params)
            if resp.status_code != 200:
                return None
            data = resp.json()
        except Exception:
            return None
    features = data.get("features")
    if not features:
        return None
    feature = features[0]
    props = feature.get("properties", {})
    distance_m = float(props.get("track-length", 0))
    time_s = float(props.get("total-time", 0))
    if distance_m == 0:
        return None
    distance_km = distance_m / 1000
    duration_min = max(int(time_s / 60), int(distance_km / speed * 60))
    return {
        "geometry": feature["geometry"],
        "distance_km": round(distance_km, 1),
        "duration_min": duration_min,
    }


async def generate_tour_options(lat: float, lon: float, duration_min: int, mode: str = "bike") -> list[dict]:
    speed = HIKE_SPEED_KMH if mode == "hike" else BIKE_SPEED_KMH
    total_km = (duration_min / 60) * speed
    half_km = total_km / 2
    min_dist = 1.0 if mode == "hike" else 2.0
    max_dist = 20.0 if mode == "hike" else 40.0
    # Wandern: engerer Radius (trails weichen stark von Luftlinie ab)
    spread = 0.25 if mode == "hike" else 0.4
    min_km = max(min_dist, half_km * (1 - spread))
    max_km = min(max_dist, half_km * (1 + spread))

    destinations = await find_destinations(lat, lon, min_km, max_km, mode)
    if not destinations:
        raise ValueError(f"Keine Ziele zwischen {min_km:.0f} und {max_km:.0f} km gefunden.")

    random.shuffle(destinations)
    candidates = destinations[:9]
    tours = []
    for dest in candidates:
        route = await get_route(lat, lon, dest["lat"], dest["lon"], mode=mode)
        if not route:
            continue
        # Tour verwerfen wenn BRouter-Strecke mehr als 50% über Wunschdauer liegt
        if route["duration_min"] > duration_min * 1.5:
            continue
        tours.append({
            "destination": dest["name"],
            "destination_type": dest["type"],
            "destination_lat": dest["lat"],
            "destination_lon": dest["lon"],
            "destination_website": dest.get("website"),
            "destination_description": dest.get("description"),
            "distance_km": route["distance_km"],
            "duration_min": route["duration_min"],
            "geometry": route["geometry"],
            "mode": mode,
        })
        if len(tours) >= 3:
            break
    return tours


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return R * 2 * math.asin(math.sqrt(a))


def _type_label(tags: dict) -> str:
    if tags.get("natural") == "peak": return "Gipfel"
    if tags.get("tourism") == "viewpoint": return "Aussichtspunkt"
    if tags.get("natural") == "water": return "See"
    if tags.get("amenity") == "biergarten": return "Biergarten"
    if tags.get("historic") == "castle": return "Burg/Schloss"
    if tags.get("historic") == "ruins": return "Ruine"
    if tags.get("tourism") == "alpine_hut": return "Almhütte"
    if tags.get("amenity") == "shelter": return "Schutzhütte"
    if tags.get("tourism") == "picnic_site": return "Picknickplatz"
    if tags.get("natural") == "saddle": return "Sattel"
    return "Sehenswürdigkeit"
