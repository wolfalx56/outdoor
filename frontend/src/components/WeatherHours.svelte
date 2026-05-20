<script>
  export let hours = []
  export let tourDurationMin = 120

  // Zeige nur die für die Tour relevanten Stunden
  $: relevant = hours.slice(0, Math.max(4, Math.ceil(tourDurationMin / 60) + 1))

  function rainColor(prob) {
    if (prob >= 70) return '#1971c2'
    if (prob >= 40) return '#74c0fc'
    return '#adb5bd'
  }

  function bgColor(wmo) {
    if (wmo >= 95) return '#fff0f0'
    if (wmo >= 80) return '#fff9db'
    if (wmo >= 60) return '#e8f4fd'
    return 'transparent'
  }
</script>

{#if relevant.length > 0}
  <div class="hours-wrap">
    <div class="hours-label">Wetter auf der Tour</div>
    <div class="hours-scroll">
      {#each relevant as h, i}
        <div class="hour-item" style="background:{bgColor(h.wmo_code)}">
          <span class="h-time">{i === 0 ? 'Jetzt' : h.hour}</span>
          <span class="h-icon">{h.icon}</span>
          <span class="h-temp">{h.temp}°</span>
          {#if h.precip_prob >= 20}
            <span class="h-rain" style="color:{rainColor(h.precip_prob)}">{h.precip_prob}%</span>
          {/if}
          {#if h.wind_kmh >= 30}
            <span class="h-wind">💨{h.wind_kmh}</span>
          {/if}
        </div>
      {/each}
    </div>
  </div>
{/if}

<style>
  .hours-wrap { margin-top: 12px; }
  .hours-label { font-size: 11px; font-weight: 600; color: #868e96; margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px; }
  .hours-scroll {
    display: flex; gap: 6px; overflow-x: auto;
    padding-bottom: 4px;
    scrollbar-width: none;
  }
  .hours-scroll::-webkit-scrollbar { display: none; }
  .hour-item {
    display: flex; flex-direction: column; align-items: center; gap: 2px;
    min-width: 52px; padding: 8px 6px; border-radius: 10px;
    border: 1px solid #e9ecef; flex-shrink: 0;
  }
  .h-time  { font-size: 10px; font-weight: 600; color: #868e96; }
  .h-icon  { font-size: 18px; }
  .h-temp  { font-size: 13px; font-weight: 700; color: #212529; }
  .h-rain  { font-size: 10px; font-weight: 600; }
  .h-wind  { font-size: 10px; color: #495057; }
</style>
