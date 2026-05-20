<script>
  import { createEventDispatcher } from 'svelte'

  export let stormWarning = null
  export let emergencyData = null

  const dispatch = createEventDispatcher()

  $: rec = emergencyData?.recommendation
  $: returnRoute = emergencyData?.return_route
  $: shelterRoute = emergencyData?.shelter_route
  $: shelter = emergencyData?.shelter

  function levelColor(level) {
    if (level === 'safe')     return '#2d6a4f'
    if (level === 'warning')  return '#e67700'
    return '#c92a2a'
  }

  function levelBg(level) {
    if (level === 'safe')    return '#f0faf4'
    if (level === 'warning') return '#fff9db'
    return '#fff5f5'
  }
</script>

<div class="overlay-backdrop" on:click|self={() => dispatch('close')}>
  <div class="overlay-card">

    <!-- Storm Header -->
    <div class="storm-header">
      <span class="storm-icon">{stormWarning?.icon ?? '⚠️'}</span>
      <div>
        <div class="storm-title">{stormWarning?.title ?? 'Wetterwarnung'}</div>
        <div class="storm-msg">{stormWarning?.message}</div>
      </div>
      <button class="close-btn" on:click={() => dispatch('close')}>✕</button>
    </div>

    <!-- Empfehlung -->
    {#if rec}
      <div class="recommendation" style="background:{levelBg(rec.level)}; border-color:{levelColor(rec.level)}">
        <span class="rec-icon">{rec.icon}</span>
        <p class="rec-text" style="color:{levelColor(rec.level)}">{rec.text}</p>
      </div>
    {/if}

    <!-- Routenoptionen -->
    <div class="route-options">

      <!-- Rückkehr -->
      {#if returnRoute}
        <div class="route-card" class:recommended={rec?.action === 'return'}>
          <div class="route-card-header">
            <span class="route-icon">🏁</span>
            <div>
              <div class="route-title">Zurück zum Start</div>
              <div class="route-meta">{returnRoute.distance_km} km · ~{returnRoute.duration_min} min</div>
            </div>
            {#if rec?.action === 'return'}
              <span class="badge-recommended">Empfohlen</span>
            {/if}
          </div>
          <button
            class="route-btn return"
            on:click={() => dispatch('startRoute', 'return')}
          >
            Diese Route nehmen
          </button>
        </div>
      {/if}

      <!-- Schutzmöglichkeit -->
      {#if shelter && shelterRoute}
        <div class="route-card" class:recommended={rec?.action === 'shelter'}>
          <div class="route-card-header">
            <span class="route-icon">⛺</span>
            <div>
              <div class="route-title">{shelter.name}</div>
              <div class="route-meta">{shelterRoute.distance_km} km · ~{shelterRoute.duration_min} min Fußweg</div>
              {#if shelter.phone}
                <div class="route-phone"><a href="tel:{shelter.phone}">{shelter.phone}</a></div>
              {/if}
            </div>
            {#if rec?.action === 'shelter'}
              <span class="badge-recommended">Empfohlen</span>
            {/if}
          </div>
          <button
            class="route-btn shelter"
            on:click={() => dispatch('startRoute', 'shelter')}
          >
            Zur Schutzhütte
          </button>
        </div>
      {:else if !shelter}
        <div class="no-shelter">
          Keine Schutzmöglichkeit in 5 km Umkreis gefunden.
        </div>
      {/if}

    </div>
  </div>
</div>

<style>
  .overlay-backdrop {
    position: absolute; inset: 0; z-index: 50;
    background: rgba(0,0,0,0.6);
    display: flex; align-items: flex-end;
    backdrop-filter: blur(2px);
  }

  .overlay-card {
    width: 100%; background: white;
    border-radius: 24px 24px 0 0;
    padding: 20px 16px calc(20px + env(safe-area-inset-bottom));
    max-height: 85dvh; overflow-y: auto;
  }

  .storm-header {
    display: flex; align-items: center; gap: 12px;
    background: #fff5f5; border-radius: 14px; padding: 14px;
    margin-bottom: 16px;
  }
  .storm-icon  { font-size: 28px; flex-shrink: 0; }
  .storm-title { font-size: 17px; font-weight: 700; color: #c92a2a; }
  .storm-msg   { font-size: 13px; color: #862e2e; margin-top: 2px; }
  .close-btn   { margin-left: auto; background: #f1f3f5; border: none; border-radius: 50%; width: 32px; height: 32px; font-size: 14px; cursor: pointer; flex-shrink: 0; }

  .recommendation {
    border: 2px solid; border-radius: 14px;
    padding: 14px; margin-bottom: 16px;
    display: flex; gap: 10px; align-items: flex-start;
  }
  .rec-icon { font-size: 22px; flex-shrink: 0; margin-top: 1px; }
  .rec-text { font-size: 14px; font-weight: 600; line-height: 1.5; }

  .route-options { display: flex; flex-direction: column; gap: 12px; }

  .route-card {
    border: 2px solid #e9ecef; border-radius: 16px; padding: 14px;
    transition: border-color 0.15s;
  }
  .route-card.recommended { border-color: #2d6a4f; }

  .route-card-header { display: flex; gap: 10px; align-items: center; margin-bottom: 12px; }
  .route-icon  { font-size: 26px; flex-shrink: 0; }
  .route-title { font-size: 15px; font-weight: 700; color: #212529; }
  .route-meta  { font-size: 13px; color: #6c757d; margin-top: 2px; }
  .route-phone { font-size: 13px; margin-top: 4px; }
  .route-phone a { color: #1971c2; text-decoration: none; }

  .badge-recommended {
    margin-left: auto; background: #2d6a4f; color: white;
    border-radius: 20px; padding: 3px 10px; font-size: 11px; font-weight: 700;
    flex-shrink: 0; align-self: flex-start;
  }

  .route-btn {
    width: 100%; border: none; border-radius: 12px;
    padding: 13px; font-size: 15px; font-weight: 700; cursor: pointer;
  }
  .route-btn.return  { background: #2d6a4f; color: white; }
  .route-btn.shelter { background: #e67700; color: white; }
  .route-btn:active  { opacity: 0.85; }

  .no-shelter { font-size: 13px; color: #868e96; padding: 12px; text-align: center; }
</style>
