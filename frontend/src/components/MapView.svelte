<script>
  import { onMount, onDestroy, createEventDispatcher } from 'svelte'
  import maplibregl from 'maplibre-gl'
  import { fetchPOIs } from '../lib/api.js'

  export let userPos = null
  export let selectedTour = null
  export let showOverview = true
  export let activeTour = null
  export let tours = []
  export let mode = 'bike'
  export let centerOnUser = false
  export let emergencyRoutes = null

  const dispatch = createEventDispatcher()

  const LANDSHUT = [12.1525, 48.5369]
  const MAP_STYLE = 'https://tiles.openfreemap.org/styles/liberty'

  let mapContainer
  let map
  let userMarker = null
  let destMarkers = []
  let shelterMarker = null

  const BIKE_POI_COLORS = {
    biergarten: '#f4a261', restaurant: '#e76f51', werkstatt: '#457b9d',
    wasser: '#48cae4', toilette: '#adb5bd',
  }
  const HIKE_POI_COLORS = {
    alpine_hut: '#8B4513', shelter: '#6B8E23', viewpoint: '#9775fa',
    wasser: '#48cae4', toilette: '#adb5bd',
  }

  onMount(() => {
    map = new maplibregl.Map({
      container: mapContainer,
      style: MAP_STYLE,
      center: LANDSHUT,
      zoom: 11,
    })
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right')
    map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-right')
    map.on('load', () => {
      addRouteLayers()
      initPOILayer()
      addEmergencyLayers()
    })
  })

  onDestroy(() => map?.remove())

  function addRouteLayers() {
    map.addSource('route', { type: 'geojson', data: emptyGeoJSON() })
    map.addLayer({ id: 'route-shadow', type: 'line', source: 'route',
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': '#000', 'line-width': 7, 'line-opacity': 0.12 } })
    map.addLayer({ id: 'route-line', type: 'line', source: 'route',
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': '#2d6a4f', 'line-width': 5 } })
  }

  function addEmergencyLayers() {
    map.addSource('emergency-return', { type: 'geojson', data: emptyGeoJSON() })
    map.addLayer({ id: 'emergency-return-line', type: 'line', source: 'emergency-return',
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': '#868e96', 'line-width': 4, 'line-dasharray': [4, 3] } })

    map.addSource('emergency-shelter', { type: 'geojson', data: emptyGeoJSON() })
    map.addLayer({ id: 'emergency-shelter-line', type: 'line', source: 'emergency-shelter',
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': '#e67700', 'line-width': 5 } })
  }

  function initPOILayer() {
    map.addSource('pois', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
    map.addLayer({
      id: 'poi-circles', type: 'circle', source: 'pois',
      paint: {
        'circle-radius': 8,
        'circle-color': ['match', ['get', 'category'],
          'biergarten', BIKE_POI_COLORS.biergarten,
          'restaurant',  BIKE_POI_COLORS.restaurant,
          'werkstatt',   BIKE_POI_COLORS.werkstatt,
          'alpine_hut',  HIKE_POI_COLORS.alpine_hut,
          'shelter',     HIKE_POI_COLORS.shelter,
          'viewpoint',   HIKE_POI_COLORS.viewpoint,
          '#48cae4'
        ],
        'circle-stroke-width': 2,
        'circle-stroke-color': '#fff',
      },
    })
    map.on('click', 'poi-circles', (e) => {
      const p = e.features[0].properties
      new maplibregl.Popup({ offset: 12 })
        .setLngLat(e.lngLat)
        .setHTML(`<strong>${p.icon} ${p.name}</strong>${p.opening_hours ? `<br>🕐 ${p.opening_hours}` : ''}`)
        .addTo(map)
    })
    map.on('mouseenter', 'poi-circles', () => map.getCanvas().style.cursor = 'pointer')
    map.on('mouseleave', 'poi-circles', () => map.getCanvas().style.cursor = '')
  }

  async function loadPOIsForTour(tour) {
    const coords = tour.geometry.coordinates
    const mid = coords[Math.floor(coords.length / 2)]
    const radiusM = Math.min(tour.distance_km * 400, 15000)
    try {
      const data = await fetchPOIs(mid[1], mid[0], radiusM, tour.mode || mode)
      renderPOIs(data.pois)
    } catch {}
  }

  function clearPOIs() {
    if (map.getSource('pois'))
      map.getSource('pois').setData({ type: 'FeatureCollection', features: [] })
  }

  function renderPOIs(poisData) {
    const features = poisData.map(p => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: [p.lon, p.lat] },
      properties: { ...p },
    }))
    if (map.getSource('pois'))
      map.getSource('pois').setData({ type: 'FeatureCollection', features })
  }

  function showRoute(tour) {
    if (!map.getSource('route')) return
    map.getSource('route').setData(tour.geometry)
    const coords = tour.geometry.coordinates
    const bounds = coords.reduce((b, c) => b.extend(c), new maplibregl.LngLatBounds(coords[0], coords[0]))
    map.fitBounds(bounds, { padding: 60, maxZoom: 15 })
  }

  function clearRoute() {
    if (map.getSource('route')) map.getSource('route').setData(emptyGeoJSON())
    map.flyTo({ center: userPos ? [userPos.lon, userPos.lat] : LANDSHUT, zoom: 11 })
  }

  function updateUserMarker(pos) {
    if (userMarker) {
      userMarker.setLngLat([pos.lon, pos.lat])
    } else {
      const el = document.createElement('div')
      el.className = 'user-dot'
      userMarker = new maplibregl.Marker({ element: el })
        .setLngLat([pos.lon, pos.lat]).addTo(map)
    }
  }

  function updateDestMarkers(tourList) {
    destMarkers.forEach(m => m.remove())
    destMarkers = []
    if (!tourList?.length) return
    tourList.forEach((tour, i) => {
      const el = document.createElement('div')
      el.className = 'dest-marker'
      el.textContent = i + 1
      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([tour.destination_lon, tour.destination_lat])
        .setPopup(new maplibregl.Popup({ offset: 14 }).setHTML(
          `<strong>${tour.destination}</strong><br>
           <span style="color:#6c757d;font-size:12px">${tour.destination_type} · ${tour.distance_km} km · ~${tour.duration_min} min</span>
           ${tour.destination_website ? `<br><a href="${tour.destination_website}" target="_blank" style="color:#1971c2;font-size:12px">🌐 Website</a>` : ''}`
        ))
        .addTo(map)
      destMarkers.push(marker)
    })
  }

  function updateEmergencyRoutes(routes) {
    if (!map.getSource('emergency-return')) return
    if (!routes) {
      map.getSource('emergency-return').setData(emptyGeoJSON())
      map.getSource('emergency-shelter').setData(emptyGeoJSON())
      if (shelterMarker) { shelterMarker.remove(); shelterMarker = null }
      return
    }
    if (routes.return_route?.geometry)
      map.getSource('emergency-return').setData(routes.return_route.geometry)
    if (routes.shelter_route?.geometry)
      map.getSource('emergency-shelter').setData(routes.shelter_route.geometry)

    if (routes.shelter) {
      if (shelterMarker) shelterMarker.remove()
      const el = document.createElement('div')
      el.className = 'shelter-marker'
      el.textContent = '⛺'
      shelterMarker = new maplibregl.Marker({ element: el })
        .setLngLat([routes.shelter.lon, routes.shelter.lat])
        .setPopup(new maplibregl.Popup({ offset: 14 }).setHTML(`<strong>⛺ ${routes.shelter.name}</strong>`))
        .addTo(map)
    }

    // Karte auf alle Notfall-Routen zoomen
    const allCoords = []
    if (routes.return_route?.geometry?.coordinates) allCoords.push(...routes.return_route.geometry.coordinates)
    if (routes.shelter_route?.geometry?.coordinates) allCoords.push(...routes.shelter_route.geometry.coordinates)
    if (allCoords.length > 1) {
      const bounds = allCoords.reduce((b, c) => b.extend(c), new maplibregl.LngLatBounds(allCoords[0], allCoords[0]))
      map.fitBounds(bounds, { padding: 60, maxZoom: 14 })
    }
  }

  function emptyGeoJSON() {
    return { type: 'Feature', geometry: { type: 'LineString', coordinates: [] } }
  }

  $: if (map && selectedTour) showRoute(selectedTour)
  $: if (map && !selectedTour) clearRoute()
  $: if (map && userPos) updateUserMarker(userPos)
  $: if (map && activeTour) loadPOIsForTour(activeTour)
  $: if (map && !activeTour) clearPOIs()
  $: if (map && centerOnUser && userPos) {
    map.flyTo({ center: [userPos.lon, userPos.lat], zoom: 14 })
    dispatch('centeredOnUser')
  }
  $: if (map) updateDestMarkers(tours)
  $: if (map) updateEmergencyRoutes(emergencyRoutes)
</script>

<div bind:this={mapContainer} class="map"></div>

<button class="btn-gps" on:click={() => dispatch('locateMe')} title="Mein Standort">📍</button>

<style>
  .map { position: absolute; inset: 0; width: 100%; height: 100%; }

  .btn-gps {
    position: absolute;
    bottom: calc(150px + env(safe-area-inset-bottom));
    right: 16px; z-index: 10;
    width: 44px; height: 44px;
    border-radius: 50%; border: none;
    background: white;
    box-shadow: 0 2px 10px rgba(0,0,0,0.2);
    font-size: 20px; cursor: pointer;
    display: flex; align-items: center; justify-content: center;
  }

  :global(.user-dot) {
    width: 16px; height: 16px;
    background: #1a73e8; border: 3px solid white; border-radius: 50%;
    box-shadow: 0 2px 8px rgba(26,115,232,0.5);
  }

  :global(.dest-marker) {
    width: 30px; height: 30px;
    background: #2d6a4f; color: white;
    border: 2px solid white; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 14px; font-weight: 700;
    box-shadow: 0 2px 8px rgba(0,0,0,0.3); cursor: pointer;
  }

  :global(.shelter-marker) {
    width: 34px; height: 34px;
    background: #e67700;
    border: 2px solid white; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 18px;
    box-shadow: 0 2px 10px rgba(230,119,0,0.5); cursor: pointer;
  }
</style>
