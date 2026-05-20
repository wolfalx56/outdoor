<script>
  import { onMount } from 'svelte'
  import MapView from './components/MapView.svelte'
  import RoutePanel from './components/RoutePanel.svelte'
  import WeatherBar from './components/WeatherBar.svelte'
  import EmergencyOverlay from './components/EmergencyOverlay.svelte'
  import { fetchTours, fetchWeather, fetchEmergency } from './lib/api.js'

  const LANDSHUT = { lat: 48.5369, lon: 12.1525 }

  let userPos = null
  let firstGpsFix = false
  let tours = []
  let selectedTour = null
  let weather = null
  let loading = false
  let error = null
  let panelOpen = false
  let showOverview = true
  let activeTour = null
  let mode = 'bike'
  let tourStartPos = null

  let watchId = null
  let centerOnUser = false
  let gpsBlocked = false

  let stormWarning = null
  let emergencyData = null
  let showEmergency = false
  let stormIntervalId = null

  onMount(() => {
    startTracking()
    loadWeather(LANDSHUT.lat, LANDSHUT.lon)
    return () => {
      if (watchId) navigator.geolocation.clearWatch(watchId)
      if (stormIntervalId) clearInterval(stormIntervalId)
    }
  })

  function startTracking() {
    if (!navigator.geolocation) {
      userPos = LANDSHUT
      gpsBlocked = true
      return
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        userPos = { lat: pos.coords.latitude, lon: pos.coords.longitude }
        gpsBlocked = false
        if (!firstGpsFix) {
          firstGpsFix = true
          centerOnUser = true
          loadWeather(userPos.lat, userPos.lon)
        }
      },
      () => { userPos = LANDSHUT; gpsBlocked = true },
      { timeout: 8000 }
    )
    watchId = navigator.geolocation.watchPosition(
      (pos) => {
        userPos = { lat: pos.coords.latitude, lon: pos.coords.longitude }
        gpsBlocked = false
        if (!firstGpsFix) {
          firstGpsFix = true
          centerOnUser = true
          loadWeather(userPos.lat, userPos.lon)
        }
      },
      () => { gpsBlocked = true },
      { enableHighAccuracy: true, maximumAge: 5000, timeout: 10000 }
    )
  }

  function locateUser() { centerOnUser = true }

  async function loadWeather(lat, lon) {
    try { weather = await fetchWeather(lat, lon) } catch {}
  }

  async function generateTours(durationMin) {
    const pos = userPos || LANDSHUT
    loading = true; error = null; tours = []; selectedTour = null; panelOpen = true
    try {
      const data = await fetchTours(pos.lat, pos.lon, durationMin, mode)
      tours = data.tours
    } catch (e) {
      error = e.message
    } finally {
      loading = false
    }
  }

  function selectTour(tour) {
    selectedTour = tour
    showOverview = false
  }

  function startTour(tour) {
    activeTour = tour
    tourStartPos = userPos ? { ...userPos } : { ...LANDSHUT }
    panelOpen = false
    showOverview = false
    centerOnUser = true
    if (mode === 'hike') startStormChecks()
  }

  function startStormChecks() {
    checkStorm()
    stormIntervalId = setInterval(checkStorm, 20 * 60 * 1000)
  }

  async function checkStorm() {
    if (!activeTour || mode !== 'hike') return
    const pos = userPos || LANDSHUT
    try {
      const data = await fetchWeather(pos.lat, pos.lon)
      if (data.storm_warning) {
        stormWarning = data.storm_warning
        await loadEmergencyPlan(data.storm_warning.eta_min)
      } else {
        stormWarning = null
        emergencyData = null
      }
    } catch {}
  }

  async function loadEmergencyPlan(etaMin) {
    if (!tourStartPos) return
    const pos = userPos || LANDSHUT
    try {
      emergencyData = await fetchEmergency(pos.lat, pos.lon, tourStartPos.lat, tourStartPos.lon, etaMin)
    } catch {}
  }

  function backToOverview() {
    showOverview = true; selectedTour = null; activeTour = null
    stormWarning = null; emergencyData = null; showEmergency = false
    if (stormIntervalId) { clearInterval(stormIntervalId); stormIntervalId = null }
  }

  function startEmergencyRoute(type) {
    if (!emergencyData) return
    const isReturn = type === 'return'
    const route = isReturn ? emergencyData.return_route : emergencyData.shelter_route
    if (!route) return
    const dest = isReturn
      ? { lat: tourStartPos.lat, lon: tourStartPos.lon, name: 'Startpunkt', type: 'Startpunkt' }
      : { lat: emergencyData.shelter.lat, lon: emergencyData.shelter.lon, name: emergencyData.shelter.name, type: 'Schutzhütte' }
    activeTour = {
      destination: dest.name,
      destination_type: dest.type,
      destination_lat: dest.lat,
      destination_lon: dest.lon,
      distance_km: route.distance_km,
      duration_min: route.duration_min,
      geometry: route.geometry,
      mode: 'hike',
    }
    showEmergency = false; panelOpen = false; showOverview = false; centerOnUser = true
  }
</script>

<div class="app">
  <MapView
    {userPos}
    {selectedTour}
    {showOverview}
    {activeTour}
    {tours}
    {mode}
    {centerOnUser}
    emergencyRoutes={showEmergency && emergencyData ? emergencyData : null}
    on:locateMe={locateUser}
    on:centeredOnUser={() => centerOnUser = false}
  />

  {#if gpsBlocked && showOverview && !panelOpen}
    <div class="gps-banner">
      📍 Kein GPS — Startpunkt: Landshut-Mitte
    </div>
  {/if}

  {#if weather && !gpsBlocked && !panelOpen && showOverview}
    <WeatherBar days={weather.days} />
  {/if}

  <!-- Unwetterwarnung (nur aktive Wandertour) -->
  {#if stormWarning && activeTour && mode === 'hike' && !showEmergency}
    <button class="storm-banner" on:click={() => showEmergency = true}>
      {stormWarning.icon} <strong>{stormWarning.title}</strong> — {stormWarning.message}
      &nbsp;· Notfallplan öffnen →
    </button>
  {/if}

  <!-- Notfall-Overlay -->
  {#if showEmergency && emergencyData}
    <EmergencyOverlay
      {stormWarning}
      {emergencyData}
      on:close={() => showEmergency = false}
      on:startRoute={(e) => startEmergencyRoute(e.detail)}
    />
  {/if}

  <!-- Aktive Tour: Info-Leiste -->
  {#if activeTour && !showEmergency}
    <div class="tour-bar" class:emergency={!!stormWarning}>
      <button class="btn-back-inline" on:click={backToOverview}>←</button>
      <div class="tour-bar-info">
        <span class="tour-bar-dest">{activeTour.destination}</span>
        <span class="tour-bar-meta">{activeTour.distance_km} km · ~{activeTour.duration_min} min</span>
      </div>
      {#if stormWarning}
        <button class="storm-pill" on:click={() => showEmergency = true}>
          {stormWarning.icon} Notfall
        </button>
      {/if}
    </div>
  {:else if !showOverview && !showEmergency}
    <button class="btn-back" on:click={backToOverview}>← Übersicht</button>
  {/if}

  <!-- Modus-Toggle + FAB -->
  {#if showOverview && !panelOpen}
    <div class="fab-area">
      <div class="mode-toggle">
        <button class="mode-btn" class:active={mode === 'bike'} on:click={() => { mode = 'bike'; tours = [] }}>
          🚴 Rad
        </button>
        <button class="mode-btn" class:active={mode === 'hike'} on:click={() => { mode = 'hike'; tours = [] }}>
          🥾 Wandern
        </button>
      </div>
      <button class="fab" class:hike={mode === 'hike'} on:click={() => panelOpen = true}>
        Tour planen
      </button>
    </div>
  {/if}

  <!-- Panel -->
  {#if panelOpen}
    <RoutePanel
      {tours}
      {loading}
      {error}
      {mode}
      {weather}
      on:generate={(e) => generateTours(e.detail)}
      on:select={(e) => selectTour(e.detail)}
      on:start={(e) => startTour(e.detail)}
      on:modeChange={(e) => { mode = e.detail; tours = []; selectedTour = null }}
      on:close={() => { panelOpen = false; tours = []; selectedTour = null }}
    />
  {/if}
</div>

<style>
  .app {
    position: relative;
    width: 100%;
    height: 100vh;
    height: 100dvh;
    overflow: hidden;
  }

  .tour-bar {
    position: absolute;
    top: 12px; left: 12px; right: 12px;
    z-index: 20;
    background: white;
    border-radius: 16px;
    padding: 12px 16px;
    display: flex;
    align-items: center;
    gap: 12px;
    box-shadow: 0 2px 16px rgba(0,0,0,0.18);
    transition: border 0.2s;
  }

  .tour-bar.emergency { border: 2px solid #e03131; }

  .btn-back-inline {
    background: #f1f3f5; border: none; border-radius: 50%;
    width: 36px; height: 36px; font-size: 18px; cursor: pointer; flex-shrink: 0;
  }

  .tour-bar-info { flex: 1; display: flex; flex-direction: column; gap: 2px; min-width: 0; }
  .tour-bar-dest { font-size: 15px; font-weight: 700; color: #212529; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .tour-bar-meta { font-size: 13px; color: #6c757d; }

  .storm-pill {
    background: #fff5f5; border: 1px solid #ffa8a8; border-radius: 20px;
    padding: 6px 12px; font-size: 13px; font-weight: 600; color: #c92a2a;
    cursor: pointer; flex-shrink: 0;
  }

  .storm-banner {
    position: absolute;
    top: 76px; left: 12px; right: 12px;
    z-index: 25;
    background: #c92a2a; color: white;
    border: none; border-radius: 14px;
    padding: 12px 16px;
    font-size: 13px; text-align: left;
    cursor: pointer;
    box-shadow: 0 4px 20px rgba(201,42,42,0.4);
    animation: pulse 2s ease-in-out infinite;
  }

  @keyframes pulse {
    0%, 100% { box-shadow: 0 4px 20px rgba(201,42,42,0.4); }
    50%       { box-shadow: 0 4px 28px rgba(201,42,42,0.7); }
  }

  .btn-back {
    position: absolute; top: 16px; left: 16px; z-index: 20;
    background: white; border: none; border-radius: 24px;
    padding: 10px 18px; font-size: 15px; font-weight: 600;
    box-shadow: 0 2px 12px rgba(0,0,0,0.18); cursor: pointer;
  }

  .fab-area {
    position: absolute;
    bottom: calc(24px + env(safe-area-inset-bottom));
    left: 50%; transform: translateX(-50%);
    z-index: 20;
  }

  .fab {
    background: #2d6a4f; color: white;
    border: none; border-radius: 32px;
    padding: 16px 32px; font-size: 17px; font-weight: 700;
    box-shadow: 0 4px 20px rgba(45,106,79,0.45);
    cursor: pointer; white-space: nowrap;
    transition: background 0.2s, box-shadow 0.2s;
  }

  .fab.hike {
    background: #6b4226;
    box-shadow: 0 4px 20px rgba(107,66,38,0.45);
  }

  .fab:active { transform: scale(0.97); }

  .mode-toggle {
    display: flex; gap: 0; margin-bottom: 10px;
    background: rgba(255,255,255,0.92); border-radius: 22px;
    padding: 4px; box-shadow: 0 2px 10px rgba(0,0,0,0.15);
    backdrop-filter: blur(8px);
  }
  .mode-btn {
    flex: 1; border: none; border-radius: 18px;
    padding: 10px 18px; font-size: 15px; font-weight: 600;
    background: transparent; color: #495057; cursor: pointer;
    transition: all 0.18s;
  }
  .mode-btn.active {
    background: #2d6a4f; color: white;
    box-shadow: 0 2px 8px rgba(45,106,79,0.35);
  }
  .mode-btn.active:last-child { background: #6b4226; box-shadow: 0 2px 8px rgba(107,66,38,0.35); }

  .gps-banner {
    position: absolute; top: 12px; left: 12px; right: 12px; z-index: 20;
    background: rgba(255,243,205,0.95); border: 1px solid #ffc107;
    border-radius: 12px; padding: 10px 14px;
    font-size: 13px; color: #664d03; text-align: center;
    backdrop-filter: blur(8px);
  }
</style>
