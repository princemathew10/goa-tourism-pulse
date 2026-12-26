/* Goa Tourism Pulse — Interactive 12-Month Goa Heatmap (Free Esri/OSM Tiles + Real GeoJSON + Google Maps/Search Links) */
window.GoaMap = (function () {
  let map = null;
  let baseTileLayer = null;
  let geoLayer = null;
  let heatLayerGroup = null;
  let markerLayerGroup = null;
  let venuesData = [];
  let footfallData = null;
  let currentMonth = new Date().getMonth() + 1;
  let currentLayer = 'footfall';
  let currentZone = 'all';
  let currentBasemap = 'topo';
  let playTimer = null;
  let onVenueSelect = null;

  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const FULL_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

  // Free, NO-API-KEY public basemaps (replaces CARTO which now requires an API key)
  const BASEMAPS = {
    topo: {
      url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}',
      options: {
        attribution: 'Tiles &copy; Esri &mdash; OpenStreetMap contributors',
        maxZoom: 17,
        minZoom: 8
      }
    },
    osm: {
      url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
      options: {
        attribution: '&copy; OpenStreetMap contributors',
        maxZoom: 18,
        minZoom: 8
      }
    },
    satellite: {
      url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
      options: {
        attribution: 'Tiles &copy; Esri &mdash; Earthstar Geographics',
        maxZoom: 17,
        minZoom: 8
      }
    }
  };

  const ZONE_BOUNDS = {
    all: [[14.88, 73.65], [15.79, 74.36]],
    'North Goa': [[15.44, 73.66], [15.76, 74.02]],
    'South Goa': [[14.92, 73.86], [15.36, 74.16]],
    'Hinterland': [[15.22, 73.88], [15.70, 74.36]]
  };

  function googleMapsUrl(v) {
    return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(v.name + ', Goa, India')}`;
  }

  function googleSearchUrl(v) {
    return `https://www.google.com/search?q=${encodeURIComponent(v.name + ' Goa')}`;
  }

  function heatColor(val) {
    if (val >= 85) return '#B83B28';
    if (val >= 70) return '#D9643A';
    if (val >= 55) return '#E59B38';
    if (val >= 38) return '#2F948D';
    return '#1D6472';
  }

  function sentimentColor(s) {
    if (s >= 0.85) return '#267754';
    if (s >= 0.70) return '#459B82';
    if (s >= 0.55) return '#C87E21';
    return '#C2593F';
  }

  function waterColor(v) {
    if (!v.water_risk) return '#8AA0A4';
    if (v.water_risk.includes('Blue Flag')) return '#146C78';
    if (v.water_risk.includes('High')) return '#B83B28';
    if (v.water_risk.includes('Moderate')) return '#D4882A';
    return '#267754';
  }

  function setBasemap(key) {
    if (!map || !BASEMAPS[key]) return;
    currentBasemap = key;
    if (baseTileLayer) map.removeLayer(baseTileLayer);
    const cfg = BASEMAPS[key];
    baseTileLayer = L.tileLayer(cfg.url, cfg.options).addTo(map);
    baseTileLayer.bringToBack();
  }

  function init(venues, footfall, geojson, selectCallback) {
    venuesData = venues;
    footfallData = footfall;
    onVenueSelect = selectCallback;

    const el = document.getElementById('goa-map');
    if (!el || map) return;

    const ey = document.getElementById('heatmap-eyebrow');
    if (ey) ey.textContent = `Spatial Seasonality · ${venues.length} OpenStreetMap-Verified Spots`;

    map = L.map('goa-map', {
      zoomControl: true,
      scrollWheelZoom: true
    }).fitBounds(ZONE_BOUNDS.all, { padding: [16, 16] });

    setBasemap('topo');

    // Crisp real OpenStreetMap district boundary overlay
    if (geojson) {
      geoLayer = L.geoJSON(geojson, {
        style: feature => ({
          color: '#0F3D46',
          weight: 1.8,
          dashArray: '4 4',
          opacity: 0.55,
          fillColor: feature.properties.name === 'North Goa' ? '#146C78' : '#C87E21',
          fillOpacity: 0.05
        })
      }).addTo(map);
    }

    heatLayerGroup = L.layerGroup().addTo(map);
    markerLayerGroup = L.layerGroup().addTo(map);

    buildMonthStrip();
    bindControls();
    render();
  }

  function buildMonthStrip() {
    const track = document.getElementById('months-track');
    if (!track) return;
    track.innerHTML = footfallData.monthly_2025.map(m => {
      const lblL = (m.total / 100000).toFixed(1) + 'L';
      return `<button class="month-pill ${m.month === currentMonth ? 'active' : ''}" data-month="${m.month}" role="tab" aria-selected="${m.month === currentMonth}">
        <strong>${m.label}</strong>
        <small>${lblL}</small>
      </button>`;
    }).join('');

    track.querySelectorAll('.month-pill').forEach(btn => {
      btn.addEventListener('click', () => {
        stopPlay();
        currentMonth = Number(btn.dataset.month);
        render();
      });
    });
  }

  function bindControls() {
    document.querySelectorAll('#map-basemap-toggle .seg-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('#map-basemap-toggle .seg-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        setBasemap(btn.dataset.basemap);
      });
    });

    document.querySelectorAll('#map-layer-toggle .seg-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('#map-layer-toggle .seg-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currentLayer = btn.dataset.layer;
        render();
      });
    });

    document.querySelectorAll('#map-zone-toggle .seg-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('#map-zone-toggle .seg-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currentZone = btn.dataset.zone;
        map.flyToBounds(ZONE_BOUNDS[currentZone], { padding: [20, 20], duration: 0.6 });
        render();
      });
    });

    const playBtn = document.getElementById('btn-play-months');
    if (playBtn) {
      playBtn.addEventListener('click', () => {
        if (playTimer) stopPlay();
        else startPlay();
      });
    }
  }

  function startPlay() {
    const playBtn = document.getElementById('btn-play-months');
    const lbl = document.getElementById('play-label');
    playBtn.classList.add('playing');
    lbl.textContent = 'Pause';
    playTimer = setInterval(() => {
      currentMonth = (currentMonth % 12) + 1;
      render();
    }, 1150);
  }

  function stopPlay() {
    if (playTimer) {
      clearInterval(playTimer);
      playTimer = null;
    }
    const playBtn = document.getElementById('btn-play-months');
    const lbl = document.getElementById('play-label');
    if (playBtn) playBtn.classList.remove('playing');
    if (lbl) lbl.textContent = 'Play Year';
  }

  function getFiltered() {
    return venuesData.filter(v => currentZone === 'all' || v.region === currentZone);
  }

  function buildPopupHtml(v, mIdx, accentColor) {
    const heat = v.monthly_heat[mIdx];
    const gMap = googleMapsUrl(v);
    const gSearch = googleSearchUrl(v);
    const extra = currentLayer === 'water' && v.water_risk
      ? `<div style="margin:4px 0;font-weight:700;color:${accentColor}">${v.water_risk}</div>`
      : `<div style="margin:4px 0;color:#435B60">${MONTHS[mIdx]} Heat: <strong>${heat}/100</strong> · <strong>★ ${v.rating}</strong> (${v.review_count.toLocaleString()})</div>`;

    return `
      <div class="map-popup-card">
        <a href="${gSearch}" target="_blank" rel="noopener noreferrer" class="popup-title-link" title="Search ${v.name} on Google">
          ${v.name} <span style="font-size:11px">↗</span>
        </a>
        <div class="popup-sub">${v.tier} · ${v.category} · ${v.taluka}</div>
        ${extra}
        <div class="popup-sig">${v.signature}</div>
        <div class="popup-actions">
          <a href="${gMap}" target="_blank" rel="noopener noreferrer" class="popup-btn primary">Google Maps ↗</a>
          <a href="${gSearch}" target="_blank" rel="noopener noreferrer" class="popup-btn">Google Search</a>
          <button type="button" class="popup-btn" onclick="window.GoaApp && window.GoaApp.openVenueById('${v.id}')">Details</button>
        </div>
      </div>`;
  }

  function renderLegend() {
    const el = document.getElementById('map-legend');
    if (!el) return;
    if (currentLayer === 'footfall') {
      el.innerHTML = `<span><strong>${MONTHS[currentMonth - 1]} Heat:</strong></span>
        <span>Low</span>
        <span class="legend-grad" style="background:linear-gradient(90deg,#1D6472,#2F948D,#E59B38,#D9643A,#B83B28)"></span>
        <span>Peak</span>
        <span class="mono-sm" style="margin-left:4px">Click pin → Google Maps / Search</span>`;
    } else if (currentLayer === 'sentiment') {
      el.innerHTML = `<span><i class="legend-dot" style="background:#267754"></i>Delight (≥0.85)</span>
        <span><i class="legend-dot" style="background:#459B82"></i>Positive</span>
        <span><i class="legend-dot" style="background:#C87E21"></i>Mixed</span>
        <span><i class="legend-dot" style="background:#C2593F"></i>Strained</span>`;
    } else if (currentLayer === 'water') {
      el.innerHTML = `<span><i class="legend-dot" style="background:#146C78"></i>Blue Flag</span>
        <span><i class="legend-dot" style="background:#267754"></i>Low Risk</span>
        <span><i class="legend-dot" style="background:#D4882A"></i>Moderate</span>
        <span><i class="legend-dot" style="background:#B83B28"></i>High (6–8/12 fail)</span>`;
    } else {
      el.innerHTML = `<span><i class="legend-dot" style="background:#267754"></i>New Find (2025–26)</span>
        <span><i class="legend-dot" style="background:#C87E21"></i>Legacy Icon</span>`;
    }
  }

  function render() {
    if (!map) return;

    document.querySelectorAll('#months-track .month-pill').forEach(btn => {
      const active = Number(btn.dataset.month) === currentMonth;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-selected', String(active));
    });

    heatLayerGroup.clearLayers();
    markerLayerGroup.clearLayers();

    const filtered = getFiltered();
    const mIdx = currentMonth - 1;

    filtered.forEach(v => {
      const heat = v.monthly_heat[mIdx];
      let color, radiusMeters, markerRadius;

      if (currentLayer === 'footfall') {
        color = heatColor(heat);
        radiusMeters = 1400 + heat * 36;
        markerRadius = 4.5 + (heat / 100) * 4.5;
      } else if (currentLayer === 'sentiment') {
        color = sentimentColor(v.sentiment);
        radiusMeters = 2000 + v.sentiment * 2200;
        markerRadius = 6.5;
      } else if (currentLayer === 'water') {
        if (v.category !== 'Beach') return;
        color = waterColor(v);
        radiusMeters = v.water_risk && v.water_risk.includes('High') ? 5400 : 3400;
        markerRadius = 8;
      } else {
        color = v.tier === 'New Find' ? '#267754' : '#C87E21';
        radiusMeters = 2500;
        markerRadius = 6.5;
      }

      // Soft thermal heat aura
      L.circle([v.lat, v.lng], {
        radius: radiusMeters * 1.4,
        fillColor: color,
        fillOpacity: currentLayer === 'footfall' ? 0.13 : 0.15,
        stroke: false,
        interactive: false
      }).addTo(heatLayerGroup);

      L.circle([v.lat, v.lng], {
        radius: radiusMeters * 0.78,
        fillColor: color,
        fillOpacity: currentLayer === 'footfall' ? 0.25 : 0.22,
        stroke: false,
        interactive: false
      }).addTo(heatLayerGroup);

      const dot = L.circleMarker([v.lat, v.lng], {
        radius: markerRadius,
        color: '#FFFFFF',
        weight: 1.5,
        fillColor: color,
        fillOpacity: 0.94
      }).addTo(markerLayerGroup);

      dot.bindPopup(buildPopupHtml(v, mIdx, color), { maxWidth: 280, minWidth: 220 });
      dot.bindTooltip(
        `<span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:11.5px;font-weight:600">${v.name}</span> <span style="color:#6C8084;font-size:11px">(${v.rating}★)</span>`,
        { direction: 'top', offset: [0, -5] }
      );
    });

    renderLegend();
    renderSidebar(filtered, mIdx);
  }

  function renderSidebar(filtered, mIdx) {
    const mInfo = footfallData.monthly_2025[mIdx];
    document.getElementById('side-season').textContent = mInfo.season;
    document.getElementById('side-month-title').textContent = `${FULL_MONTHS[mIdx]} in Goa`;
    document.getElementById('side-weather').textContent = mInfo.weather;
    document.getElementById('side-total').textContent = (mInfo.total / 100000).toFixed(2) + 'L';
    document.getElementById('side-domestic').textContent = (mInfo.domestic / 100000).toFixed(2) + 'L';
    document.getElementById('side-foreign').textContent = (mInfo.foreign / 1000).toFixed(1) + 'K';
    document.getElementById('side-festivals').textContent = mInfo.festivals;
    document.getElementById('side-source').textContent = mInfo.source;

    const lblMap = {
      footfall: `${MONTHS[mIdx]} Heat Index`,
      sentiment: 'Sentiment Score',
      water: 'GSPCB Status',
      tier: 'Rising New Finds'
    };
    document.getElementById('side-layer-label').textContent = lblMap[currentLayer];

    let list = [...filtered];
    if (currentLayer === 'water') {
      list = list.filter(v => v.category === 'Beach').sort((a, b) => {
        const score = x => x.water_risk?.includes('High') ? 3 : x.water_risk?.includes('Moderate') ? 2 : 1;
        return score(b) - score(a);
      });
    } else if (currentLayer === 'sentiment') {
      list.sort((a, b) => b.sentiment - a.sentiment);
    } else if (currentLayer === 'tier') {
      list.sort((a, b) => (b.tier === 'New Find' ? 1 : 0) - (a.tier === 'New Find' ? 1 : 0) || b.monthly_heat[mIdx] - a.monthly_heat[mIdx]);
    } else {
      list.sort((a, b) => b.monthly_heat[mIdx] - a.monthly_heat[mIdx]);
    }

    const topEl = document.getElementById('side-top-spots');
    topEl.innerHTML = list.slice(0, 7).map(v => {
      const val = currentLayer === 'sentiment'
        ? Math.round(v.sentiment * 100)
        : v.monthly_heat[mIdx];
      const barColor = currentLayer === 'water' ? waterColor(v)
        : currentLayer === 'sentiment' ? sentimentColor(v.sentiment)
        : currentLayer === 'tier' ? (v.tier === 'New Find' ? '#267754' : '#C87E21')
        : heatColor(val);
      const rightTxt = currentLayer === 'water' ? (v.water_risk?.split(' ')[0] || 'Low')
        : currentLayer === 'sentiment' ? `${(v.sentiment * 100).toFixed(0)}% pos`
        : `${val}/100`;

      return `<div class="fav-row" data-vid="${v.id}">
        <div class="fav-top">
          <a href="${googleSearchUrl(v)}" target="_blank" rel="noopener noreferrer" class="fav-link" onclick="event.stopPropagation()" title="Google Search ${v.name}">${v.name}</a>
          <span class="mono-sm" style="color:${barColor};font-weight:700">${rightTxt}</span>
        </div>
        <div class="fav-sub">
          <span>${v.taluka} · ${v.category} · ${v.rating}★</span>
          <a href="${googleMapsUrl(v)}" target="_blank" rel="noopener noreferrer" class="fav-map-link" onclick="event.stopPropagation()">Maps ↗</a>
        </div>
        <div class="fav-bar"><i style="width:${Math.min(val, 100)}%;background:${barColor}"></i></div>
      </div>`;
    }).join('');

    topEl.querySelectorAll('.fav-row').forEach(row => {
      row.addEventListener('click', () => {
        const venue = venuesData.find(x => x.id === row.dataset.vid);
        if (venue) {
          map.flyTo([venue.lat, venue.lng], 13, { duration: 0.6 });
          L.popup({ maxWidth: 280, minWidth: 220 })
            .setLatLng([venue.lat, venue.lng])
            .setContent(buildPopupHtml(venue, mIdx, heatColor(venue.monthly_heat[mIdx])))
            .openOn(map);
        }
      });
    });
  }

  function invalidate() {
    if (map) {
      setTimeout(() => map.invalidateSize(), 120);
    }
  }

  return { init, invalidate, stopPlay, googleMapsUrl, googleSearchUrl };
})();
