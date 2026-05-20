<script>
  import { createEventDispatcher } from 'svelte'
  import ElevationProfile from './ElevationProfile.svelte'
  import WeatherHours from './WeatherHours.svelte'
  import { fetchWeather } from '../lib/api.js'

  export let tours = []
  export let loading = false
  export let error = null
  export let mode = 'bike'
  export let weather = null

  const dispatch = createEventDispatcher()

  const DURATIONS = [
    { label: '1 Stunde',   value: 60,  emoji: '🌿' },
    { label: '2 Stunden',  value: 120, emoji: '🌄' },
    { label: '3 Stunden',  value: 180, emoji: '🏔️' },
    { label: '4+ Stunden', value: 270, emoji: '🗻' },
  ]

  let selectedDuration = null
  let previewTour = null
  let destWeather = null
  let loadingDestWeather = false

  async function loadDestWeather(tour) {
    if (mode !== 'hike') return
    loadingDestWeather = true
    destWeather = null
    try {
      destWeather = await fetchWeather(tour.destination_lat, tour.destination_lon)
    } catch {}
    loadingDestWeather = false
  }

  function generate(duration) {
    selectedDuration = duration
    previewTour = null
    destWeather = null
    dispatch('generate', duration)
  }

  function selectTour(tour) {
    previewTour = tour
    dispatch('select', tour)
    loadDestWeather(tour)
  }
</script>

<div class="panel">
  <div class="panel-header">
    <span class="panel-title">Tour planen</span>
    <button class="close-btn" on:click={() => dispatch('close')}>✕</button>
  </div>

  <!-- Dauer wählen -->
  <div class="duration-grid">
    {#each DURATIONS as d}
      <button
        class="duration-btn"
        class:active={selectedDuration === d.value}
        on:click={() => generate(d.value)}
      >
        <span class="d-emoji">{d.emoji}</span>
        <span class="d-label">{d.label}</span>
      </button>
    {/each}
  </div>

  {#if loading}
    <div class="status">
      <div class="spinner"></div>
      <p>{mode === 'hike' ? 'Suche Wanderziele…' : 'Suche Radlziele…'}</p>
    </div>
  {/if}

  {#if error}
    <div class="error-box">⚠️ {error}</div>
  {/if}

  {#if tours.length > 0}
    <div class="tour-list">
      {#each tours as tour}
        <button
          class="tour-card"
          class:selected={previewTour === tour}
          on:click={() => selectTour(tour)}
        >
          <div class="tour-header">
            <span class="tour-dest">{tour.destination}</span>
            <span class="tour-type-badge">{tour.destination_type}</span>
          </div>
          {#if tour.destination_description}
            <p class="tour-description">{tour.destination_description}</p>
          {/if}
          <div class="tour-meta">
            <span>📍 {tour.distance_km} km</span>
            <span>⏱️ ~{tour.duration_min} min</span>
            {#if tour.destination_website}
              <a class="tour-website" href={tour.destination_website} target="_blank" rel="noopener" on:click|stopPropagation>
                🌐 Website
              </a>
            {/if}
          </div>

          {#if previewTour === tour}
            <ElevationProfile routeGeometry={tour.geometry} />

            <!-- Wetter am Ziel (nur Wandermodus) -->
            {#if mode === 'hike'}
              {#if loadingDestWeather}
                <p class="weather-loading">🌤️ Wetter am Ziel wird geladen…</p>
              {:else if destWeather?.next_hours?.length}
                <WeatherHours hours={destWeather.next_hours} tourDurationMin={tour.duration_min} />
                {#if destWeather.storm_warning}
                  <div class="dest-storm-warn">
                    {destWeather.storm_warning.icon} <strong>{destWeather.storm_warning.title}</strong>
                    am Ziel: {destWeather.storm_warning.message}
                  </div>
                {/if}
              {/if}
            {/if}

            <button class="start-btn" class:hike={mode === 'hike'}
              on:click|stopPropagation={() => dispatch('start', tour)}>
              Los! →
            </button>
          {/if}
        </button>
      {/each}
    </div>
  {/if}
</div>

<style>
  .panel {
    position: absolute; bottom: 0; left: 0; right: 0; z-index: 30;
    background: white; border-radius: 20px 20px 0 0;
    box-shadow: 0 -4px 24px rgba(0,0,0,0.15);
    padding: 12px 16px;
    max-height: 58dvh; overflow-y: auto;
  }

  .panel-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
  .panel-title  { font-size: 18px; font-weight: 700; }
  .close-btn    { background: #f1f3f5; border: none; border-radius: 50%; width: 32px; height: 32px; font-size: 14px; cursor: pointer; }

  .mode-toggle  { display: flex; gap: 8px; margin-bottom: 12px; }
  .mode-btn {
    flex: 1; padding: 10px; border: 2px solid #e9ecef; border-radius: 14px;
    background: white; font-size: 14px; font-weight: 600; cursor: pointer; transition: all 0.15s;
  }
  .mode-btn.active { border-color: #2d6a4f; background: #f0faf4; color: #2d6a4f; }
  .mode-btn.active:last-child { border-color: #6b4226; background: #fdf3ec; color: #6b4226; }

  .duration-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-bottom: 16px; }
  .duration-btn {
    display: flex; flex-direction: row; align-items: center; gap: 8px;
    padding: 10px 12px; border: 2px solid #e9ecef; border-radius: 14px;
    background: white; cursor: pointer; transition: all 0.15s;
  }
  .duration-btn.active { border-color: #2d6a4f; background: #f0faf4; }
  .d-emoji { font-size: 20px; }
  .d-label { font-size: 14px; font-weight: 600; color: #495057; }

  .status { display: flex; flex-direction: column; align-items: center; padding: 24px; gap: 12px; color: #6c757d; }
  .spinner { width: 32px; height: 32px; border: 3px solid #e9ecef; border-top-color: #2d6a4f; border-radius: 50%; animation: spin 0.8s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }

  .error-box { background: #fff5f5; border: 1px solid #ffc9c9; border-radius: 10px; padding: 12px 16px; color: #c92a2a; font-size: 14px; margin-bottom: 12px; }

  .tour-list { display: flex; flex-direction: column; gap: 10px; }

  .tour-card {
    width: 100%; text-align: left; background: white;
    border: 2px solid #e9ecef; border-radius: 14px; padding: 14px;
    cursor: pointer; transition: border-color 0.15s;
  }
  .tour-card.selected { border-color: #2d6a4f; background: #f0faf4; }

  .tour-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
  .tour-dest   { font-size: 15px; font-weight: 700; color: #212529; }
  .tour-type-badge { font-size: 11px; background: #e9ecef; color: #495057; border-radius: 20px; padding: 2px 8px; }
  .tour-description { font-size: 12px; color: #495057; margin: 4px 0 6px; line-height: 1.4; }
  .tour-meta { display: flex; gap: 12px; font-size: 13px; color: #6c757d; align-items: center; flex-wrap: wrap; }
  .tour-website { color: #1971c2; text-decoration: none; font-size: 13px; }

  .weather-loading { margin-top: 10px; font-size: 12px; color: #868e96; }

  .dest-storm-warn {
    margin-top: 10px; padding: 8px 12px;
    background: #fff9db; border: 1px solid #ffc107; border-radius: 10px;
    font-size: 12px; color: #664d03;
  }

  .start-btn {
    margin-top: 12px; width: 100%; background: #2d6a4f; color: white;
    border: none; border-radius: 12px; padding: 14px;
    font-size: 16px; font-weight: 700; cursor: pointer;
  }
  .start-btn.hike { background: #6b4226; }
  .start-btn:active { opacity: 0.85; }
</style>
