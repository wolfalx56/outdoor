const BASE = '/radwandern/api'

export async function fetchTours(lat, lon, durationMin, mode = 'bike') {
  const res = await fetch(`${BASE}/tours?lat=${lat}&lon=${lon}&duration_min=${durationMin}&mode=${mode}`)
  if (!res.ok) throw new Error('Tour-Generierung fehlgeschlagen')
  return res.json()
}

export async function fetchPOIs(lat, lon, radiusM = 8000, mode = 'bike') {
  const res = await fetch(`${BASE}/pois?lat=${lat}&lon=${lon}&radius_m=${radiusM}&mode=${mode}`)
  if (!res.ok) throw new Error('POI-Abfrage fehlgeschlagen')
  return res.json()
}

export async function fetchWeather(lat, lon) {
  const res = await fetch(`${BASE}/weather?lat=${lat}&lon=${lon}`)
  if (!res.ok) throw new Error('Wetterabfrage fehlgeschlagen')
  return res.json()
}

export async function fetchEmergency(lat, lon, startLat, startLon, stormEtaMin) {
  const url = `${BASE}/emergency?lat=${lat}&lon=${lon}&start_lat=${startLat}&start_lon=${startLon}&storm_eta_min=${stormEtaMin}`
  const res = await fetch(url)
  if (!res.ok) throw new Error('Notfallplan fehlgeschlagen')
  return res.json()
}
