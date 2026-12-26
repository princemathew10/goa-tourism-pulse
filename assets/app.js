/* Goa Tourism Pulse — Main Dashboard Application Controller */
(function () {
  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  let state = {
    footfall: null,
    venues: null,
    insights: null,
    live: null,
    geojson: null,
    reportMd: ''
  };

  async function loadData() {
    const [footfall, venues, insights, live, geojson, reportMd] = await Promise.all([
      fetch('./data/official_footfall.json').then(r => r.json()),
      fetch('./data/venues.json').then(r => r.json()),
      fetch('./data/monthly_insights.json').then(r => r.json()),
      fetch('./data/live_signals.json').then(r => r.json()).catch(() => ({ headlines: [], connectors: {} })),
      fetch('./assets/goa_coastline.geojson').then(r => r.json()).catch(() => null),
      fetch('./reports/latest_report.md').then(r => r.ok ? r.text() : '').catch(() => '')
    ]);
    state = { footfall, venues, insights, live, geojson, reportMd };
  }

  function switchTab(tab) {
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
    document.querySelectorAll('.view').forEach(v => v.classList.toggle('active', v.id === `view-${tab}`));
    if (tab === 'heatmap') {
      GoaMap.invalidate();
    } else {
      GoaMap.stopPlay();
    }
    window.scrollTo({ top: 0, behavior: 'smooth' });
    history.replaceState(null, '', `#${tab}`);
  }

  function bindNavigation() {
    document.querySelectorAll('[data-tab]').forEach(btn => {
      btn.addEventListener('click', () => switchTab(btn.dataset.tab));
    });
    document.querySelectorAll('[data-jump]').forEach(el => {
      el.addEventListener('click', e => {
        e.preventDefault();
        switchTab(el.dataset.jump);
      });
    });
    document.querySelector('[data-nav="overview"]')?.addEventListener('click', e => {
      e.preventDefault();
      switchTab('overview');
    });
  }

  function esc(str) {
    return String(str ?? '')
      .replaceAll('&', '&amp;')
      .replaceAll('<', '&lt;')
      .replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;')
      .replaceAll("'", '&#39;');
  }

  function formatSourceSummary(mm) {
    const sb = mm.source_breakdown || {};
    const entries = Object.entries(sb);
    if (!entries.length) {
      return `Analyzed ${mm.total_reviews_analyzed} reviews across ${state.venues.length} Goa spots · LDA perplexity ${mm.lda_perplexity}`;
    }
    let gmaps = 0;
    let reddit = 0;
    let other = 0;
    let synth = 0;
    entries.forEach(([src, cnt]) => {
      const s = src.toLowerCase();
      if (s.includes('google maps') || s.includes('google places')) gmaps += cnt;
      else if (s.includes('reddit')) reddit += cnt;
      else if (s.includes('structured corpus')) synth += cnt;
      else other += cnt;
    });
    const parts = [];
    if (gmaps) parts.push(`${gmaps} Google Maps`);
    if (reddit) parts.push(`${reddit} Verified Reddit`);
    if (other) parts.push(`${other} Imported`);
    if (synth) parts.push(`${synth} Starter Corpus`);
    const label = mm.corpus_provenance === 'live_verified_google_maps_and_reddit'
      ? 'real verified reviews'
      : 'reviews';
    return `Analyzed ${mm.total_reviews_analyzed} ${label} (${parts.join(' + ')}) across ${state.venues.length} Goa spots · LDA perplexity ${mm.lda_perplexity}`;
  }

  function renderOverview() {
    const h25 = state.footfall.headline_2025;
    const h26 = state.footfall.headline_2026_ytd;
    const mm = state.insights.model_metadata;
    const topPain = state.insights.topics[0];
    const cycleLabel = state.insights.report_month_label || state.insights.report_month;

    document.getElementById('report-cycle-chip').textContent = `Cycle · ${cycleLabel}`;
    const vh = document.getElementById('verdict-heading');
    if (vh) vh.textContent = `${cycleLabel} Executive Synthesis`;
    const dl2 = document.getElementById('btn-download-report-2');
    if (dl2) dl2.textContent = `Download ${cycleLabel} Report (.md)`;
    const dragEy = document.getElementById('drag-eyebrow');
    if (dragEy) dragEy.textContent = `Topic Model · n=${mm.negative_reviews_modeled} Critical Reviews`;
    document.getElementById('llm-mode-badge').textContent = state.insights.llm_mode.startsWith('ollama')
      ? `Local LLM: ${state.insights.llm_mode}`
      : (mm.corpus_provenance === 'live_verified_google_maps_and_reddit'
        ? 'Live Verified Reviews · Ollama-Ready'
        : 'Engine: Guided TF-IDF/LDA · Ollama-Ready');
    document.getElementById('executive-summary-text').textContent = state.insights.executive_summary;
    document.getElementById('total-gap-label').textContent = `−${mm.total_rating_drag.toFixed(2)}★`;
    document.getElementById('corpus-note').textContent = formatSourceSummary(mm);

    const kpis = [
      {
        label: '2025 Official Total',
        value: '10.80M',
        delta: `+${h25.yoy_growth_pct}% YoY · all-time high`,
        cls: 'up'
      },
      {
        label: '2026 Jan–Nov YTD',
        value: '9.70M',
        delta: `+${h26.yoy_total_pct}% vs 2025 (dom +${h26.yoy_domestic_pct}%)`,
        cls: 'up'
      },
      {
        label: 'Implied Foreign (2026)',
        value: '3.67L',
        delta: `${h26.yoy_foreign_implied_pct}% YoY (vs −42% vs 2017)`,
        cls: 'down'
      },
      {
        label: 'Monsoon (Jun–Sep 2026)',
        value: '3.05M',
        delta: `+${h26.yoy_monsoon_pct}% YoY · hinterland surge`,
        cls: 'up'
      },
      {
        label: '#1 Rating-Hurting Driver',
        value: `−${topPain.rating_drag_stars.toFixed(2)}★`,
        delta: `${topPain.title.split(' & ')[0]} (${topPain.share_of_negative_pct}% neg)`,
        cls: 'down'
      }
    ];

    document.getElementById('overview-kpis').innerHTML = kpis.map(k => `
      <div class="kpi-card">
        <span class="kpi-label">${k.label}</span>
        <strong class="kpi-val">${k.value}</strong>
        <span class="kpi-delta ${k.cls}">${k.delta}</span>
      </div>`).join('');

    GoaCharts.renderAnnualArrivals(state.footfall, 'stacked');
    GoaCharts.renderRatingDrag(state.insights);
    GoaCharts.renderMonthlyPulse(state.footfall);
    GoaCharts.renderEntryModes(state.footfall, 'scheduled');
    GoaCharts.renderWaterQuality(state.footfall);

    document.querySelectorAll('#annual-chart-mode .seg-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('#annual-chart-mode .seg-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        GoaCharts.renderAnnualArrivals(state.footfall, btn.dataset.mode);
      });
    });

    document.querySelectorAll('#entry-mode-tabs .seg-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('#entry-mode-tabs .seg-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        GoaCharts.renderEntryModes(state.footfall, btn.dataset.entry);
      });
    });

    const inf = state.footfall.infrastructure;
    const infItems = [
      { v: inf.registered_hotels.toLocaleString(), l: 'Registered Hotels', s: `${inf.rooms.toLocaleString()} rooms` },
      { v: inf.beds.toLocaleString(), l: 'Licensed Beds', s: `${inf.coastline_km} km coastline` },
      { v: String(inf.classified_homestays), l: 'Classified Homestays', s: `Up from ~${inf.homestays_5yr_ago} (5 yrs ago)` },
      { v: `${inf.beaches_with_lifeguards} / ${inf.beaches_with_cleaning}`, l: 'Lifeguard / Cleaned', s: 'Beach safety coverage' },
      { v: '2 Beaches', l: 'Blue Flag Certified', s: inf.blue_flag_beaches.join(' & ') },
      { v: `₹${inf.central_assistance_cr} Cr+`, l: 'Central Tourism Aid', s: `Helpline: ${inf.tourism_helpline}` }
    ];
    document.getElementById('infra-list').innerHTML = infItems.map(i => `
      <div class="infra-item">
        <strong>${i.v}</strong>
        <span>${i.l}</span>
        <small>${i.s}</small>
      </div>`).join('');
  }

  function renderDiagnostics() {
    const drawTopics = (cat = 'all') => {
      const list = state.insights.topics.filter(t => cat === 'all' || (t.category_breakdown && t.category_breakdown[cat] > 0));
      document.getElementById('topics-grid').innerHTML = list.map((t, idx) => `
        <article class="topic-card">
          <div class="topic-top">
            <div>
              <div class="topic-rank">RANK #${idx + 1} · ${t.review_count} CRITICAL REVIEWS</div>
              <h3>${t.title}</h3>
            </div>
            <span class="drag-badge">−${t.rating_drag_stars.toFixed(3)}★</span>
          </div>
          <div class="topic-meta-row">
            <span class="meta-pill ${t.impact === 'Critical' ? 'critical' : 'high'}">Impact: ${t.impact}</span>
            <span class="meta-pill">Effort: ${t.effort}</span>
            <span class="meta-pill">${t.share_of_negative_pct}% of neg</span>
            <span class="meta-pill">Owner: ${t.owner}</span>
          </div>
          <div class="kw-group">
            <small>Extracted TF-IDF (NMF) &amp; LDA Keywords</small>
            <div class="kw-wrap">
              ${t.nmf_keywords.map(k => `<span class="kw-chip">${k}</span>`).join('')}
              ${t.lda_keywords.filter(k => !t.nmf_keywords.includes(k)).slice(0, 4).map(k => `<span class="kw-chip lda">LDA: ${k}</span>`).join('')}
            </div>
          </div>
          ${t.sample_quotes[0] ? (() => {
            const q = t.sample_quotes[0];
            const scoreBadge = q.verification_score ? ` · ${q.verification_score}/100` : '';
            const citeText = `${esc(q.venue)} · ${q.rating}★ · ${esc(q.traveler)}${scoreBadge} (${esc(q.month)})`;
            const citeHtml = q.url
              ? `<a href="${esc(q.url)}" target="_blank" rel="noopener noreferrer" class="quote-link">${citeText} ↗</a>`
              : citeText;
            return `<blockquote class="quote-box" style="margin:0">
              “${esc(q.text)}”
              <cite>${citeHtml}</cite>
            </blockquote>`;
          })() : ''}
          <div>
            <small style="display:block;font-size:0.68rem;font-weight:700;text-transform:uppercase;color:#6C8084;margin-bottom:5px;letter-spacing:0.05em">Actionable Monthly Fix Plan</small>
            <ul class="fix-list">${t.fix_actions.map(a => `<li>${a}</li>`).join('')}</ul>
          </div>
        </article>`).join('') || '<p>No critical topic matches for this category.</p>';
    };

    drawTopics('all');
    document.getElementById('diag-category-filter').addEventListener('change', e => drawTopics(e.target.value));
  }

  function renderVenues() {
    const legacyList = state.venues.filter(v => v.tier === 'Legacy');
    const newList = state.venues.filter(v => v.tier === 'New Find');
    const avg = arr => (arr.reduce((s, x) => s + x.rating, 0) / Math.max(arr.length, 1)).toFixed(2);
    const rising = arr => arr.filter(x => x.trend === 'rising').length;

    document.getElementById('tier-summary-chips').innerHTML = `
      <div class="tier-chip">Legacy Icons: <strong>${legacyList.length} spots · ${avg(legacyList)}★ avg</strong> (${rising(legacyList)} rising)</div>
      <div class="tier-chip">New Finds 2025–26: <strong>${newList.length} spots · ${avg(newList)}★ avg</strong> (${rising(newList)} rising)</div>`;

    const applyFilters = () => {
      const q = document.getElementById('venue-search').value.trim().toLowerCase();
      const tier = document.getElementById('venue-tier').value;
      const cat = document.getElementById('venue-category').value;
      const reg = document.getElementById('venue-region').value;
      const sort = document.getElementById('venue-sort').value;

      let list = state.venues.filter(v => {
        if (tier !== 'all' && v.tier !== tier) return false;
        if (cat !== 'all' && v.category !== cat) return false;
        if (reg !== 'all' && v.region !== reg) return false;
        if (q) {
          const hay = `${v.name} ${v.taluka} ${v.region} ${v.signature} ${v.highlight} ${v.category}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      if (sort === 'trend') list.sort((a, b) => b.trend_delta - a.trend_delta || b.rating - a.rating);
      else if (sort === 'rating') list.sort((a, b) => b.rating - a.rating || b.review_count - a.review_count);
      else if (sort === 'reviews') list.sort((a, b) => b.review_count - a.review_count);
      else list.sort((a, b) => b.sentiment - a.sentiment);

      document.getElementById('venues-grid').innerHTML = list.map(v => {
        const badgeCls = v.tier === 'New Find' ? 'new' : 'legacy';
        const arrow = v.trend === 'rising' ? `↑ +${v.trend_delta.toFixed(1)}★` : v.trend === 'slipping' ? `↓ ${v.trend_delta.toFixed(1)}★` : '→ Steady';
        const gSearch = GoaMap.googleSearchUrl(v);
        const gMap = GoaMap.googleMapsUrl(v);
        const riskBadge = v.water_risk?.includes('Blue Flag')
          ? `<span class="blue-mini">Blue Flag</span>`
          : v.water_risk?.includes('High')
            ? `<span class="risk-mini">GSPCB High Risk</span>`
            : `<a href="${gMap}" target="_blank" rel="noopener noreferrer" class="fav-map-link" onclick="event.stopPropagation()">Google Maps ↗</a>`;

        return `<article class="venue-card" data-vid="${v.id}" tabindex="0" role="button" aria-label="View details for ${v.name}">
          <div class="venue-head">
            <span class="tier-badge ${badgeCls}">${v.tier}</span>
            <span class="venue-rating">★ ${v.rating.toFixed(1)}</span>
          </div>
          <div>
            <h3><a href="${gSearch}" target="_blank" rel="noopener noreferrer" class="venue-title-link" onclick="event.stopPropagation()" title="Google Search ${v.name}">${v.name}</a></h3>
            <p class="venue-sub">${v.taluka}, ${v.region} · ${v.category} · ${v.price_tier}</p>
          </div>
          <p class="venue-desc">${v.signature}</p>
          <div class="venue-foot">
            <span class="trend-tag ${v.trend}">${arrow}</span>
            ${riskBadge}
          </div>
        </article>`;
      }).join('') || '<p>No places match these filters.</p>';

      document.querySelectorAll('.venue-card').forEach(card => {
        card.addEventListener('click', () => {
          const venue = state.venues.find(x => x.id === card.dataset.vid);
          if (venue) openDrawer(venue);
        });
      });
    };

    ['venue-search', 'venue-tier', 'venue-category', 'venue-region', 'venue-sort'].forEach(id => {
      document.getElementById(id).addEventListener('input', applyFilters);
      document.getElementById(id).addEventListener('change', applyFilters);
    });
    applyFilters();
  }

  function openDrawer(v) {
    const backdrop = document.getElementById('drawer-backdrop');
    const drawer = document.getElementById('venue-drawer');
    const bestM = v.best_months.map(m => MONTHS[m - 1]).join(', ');
    const gMap = GoaMap.googleMapsUrl(v);
    const gSearch = GoaMap.googleSearchUrl(v);
    const bars = v.monthly_heat.map((h, i) => `
      <div class="drawer-bar-col">
        <div class="drawer-bar" style="height:${Math.max(h, 8)}%;background:${h >= 80 ? '#C2593F' : h >= 55 ? '#146C78' : '#8DB3B8'}" title="${MONTHS[i]}: ${h}/100"></div>
        <span>${MONTHS[i][0]}</span>
      </div>`).join('');

    document.getElementById('drawer-content').innerHTML = `
      <span class="tier-badge ${v.tier === 'New Find' ? 'new' : 'legacy'}" style="margin-bottom:8px;display:inline-block">${v.tier} · ${v.category}</span>
      <h2 style="font-size:1.6rem;color:#0F3D46;margin-bottom:4px">
        <a href="${gSearch}" target="_blank" rel="noopener noreferrer" class="venue-title-link">${v.name} ↗</a>
      </h2>
      <p class="venue-sub" style="margin-bottom:12px">${v.taluka}, ${v.region} · GPS ${v.lat.toFixed(4)}, ${v.lng.toFixed(4)}</p>

      <div class="drawer-actions">
        <a href="${gMap}" target="_blank" rel="noopener noreferrer" class="btn-primary">Open in Google Maps ↗</a>
        <a href="${gSearch}" target="_blank" rel="noopener noreferrer" class="btn-outline">Google Search ↗</a>
      </div>

      <div class="side-stats-row" style="margin-bottom:16px">
        <div><small>Rating</small><strong>★ ${v.rating}</strong></div>
        <div><small>Sentiment</small><strong>${Math.round(v.sentiment * 100)}%</strong></div>
        <div><small>Reviews</small><strong>${v.review_count >= 1000 ? (v.review_count / 1000).toFixed(1) + 'K' : v.review_count}</strong></div>
      </div>

      <p style="font-size:0.9rem;color:#0F2B31;margin-bottom:12px"><strong>Signature:</strong> ${v.signature}</p>
      <p style="font-size:0.86rem;color:#435B60;margin-bottom:14px">${v.highlight}</p>

      ${v.water_risk ? `<div style="margin-bottom:14px;padding:10px 12px;border-radius:9px;background:${v.water_risk.includes('High') ? '#FBECE8' : '#E5F2F3'};font-size:0.82rem;font-weight:600;color:${v.water_risk.includes('High') ? '#C2593F' : '#0F3D46'}">Water Quality Status: ${v.water_risk}</div>` : ''}

      <div style="margin-bottom:16px">
        <small class="eyebrow">12-Month Popularity Heat (Best: ${bestM})</small>
        <div class="drawer-mini-chart">${bars}</div>
      </div>

      <div>
        <small class="eyebrow">Key Friction Points to Fix / Watch</small>
        <ul class="fix-list">${(v.pain_points || ['No major friction flags']).map(p => `<li>${p}</li>`).join('')}</ul>
      </div>
    `;

    backdrop.hidden = false;
    drawer.setAttribute('aria-hidden', 'false');
    requestAnimationFrame(() => drawer.classList.add('open'));
  }

  window.GoaApp = {
    openVenueById(id) {
      const v = state.venues?.find(x => x.id === id);
      if (v) openDrawer(v);
    }
  };

  function closeDrawer() {
    const backdrop = document.getElementById('drawer-backdrop');
    const drawer = document.getElementById('venue-drawer');
    drawer.classList.remove('open');
    drawer.setAttribute('aria-hidden', 'true');
    setTimeout(() => { backdrop.hidden = true; }, 220);
  }

  function renderPipeline() {
    const checkedDate = (state.live.last_checked_utc || state.insights.generated_at_utc || '').slice(0, 10);
    document.getElementById('live-checked-at').textContent = `Checked: ${checkedDate}`;
    const footerEl = document.getElementById('footer-updated');
    if (footerEl && checkedDate) footerEl.textContent = `Helpline: 1364 · Auto-updated ${checkedDate}`;
    const conn = state.live.connectors || {};
    document.getElementById('connectors-grid').innerHTML = Object.entries(conn).map(([k, v]) => `
      <div class="conn-item">
        <strong>${esc(k.replaceAll('_', ' '))}</strong>
        <span>${esc(v)}</span>
      </div>`).join('');

    const audit = state.live.reddit_verification_audit || {};
    const auditEl = document.getElementById('reddit-audit-box');
    if (auditEl) {
      const scanned = audit.candidates_scanned || 0;
      const verified = audit.verified_accepted || 0;
      const rejected = audit.rejected_count || 0;
      const reasons = Object.entries(audit.rejection_reasons || {});
      const samples = (audit.verified_samples || []).slice(0, 5);
      if (!scanned) {
        auditEl.innerHTML = `<h4>6-Rule Reddit Verification Gate <span class="mono-sm">r/goatravel &amp; r/Goa</span></h4>
          <p class="mono-sm">Runs automatically in GitHub Actions with SERPAPI_KEY. Filters spam, ticket resale, itinerary questions, bots &amp; unverified claims.</p>`;
      } else {
        auditEl.innerHTML = `
          <h4>6-Rule Reddit Verification Gate <span class="mono-sm">score ≥ 60 required</span></h4>
          <div class="audit-stats">
            <span class="audit-pill">Scanned: ${scanned}</span>
            <span class="audit-pill ok">Verified: ${verified}</span>
            <span class="audit-pill rej">Rejected: ${rejected}</span>
          </div>
          ${reasons.length ? `<div class="audit-reasons">${reasons.map(([k, c]) => `<span class="audit-pill">${esc(k.replaceAll('_', ' '))}: ${c}</span>`).join('')}</div>` : ''}
          ${samples.length ? `<div class="audit-samples">${samples.map(s => `
            <a class="audit-sample-item" href="${esc(s.url)}" target="_blank" rel="noopener noreferrer">
              <strong>${esc(s.title)}</strong>
              <small>r/${esc(s.subreddit)} · ${s.verification_score}/100 · ${s.inferred_rating}★ est. · ${esc(s.matched_venue)}</small>
            </a>`).join('')}</div>` : '<p class="mono-sm">No Reddit threads met all 6 verification criteria this cycle.</p>'}`;
      }
    }

    const provNote = document.getElementById('provenance-review-note');
    if (provNote) {
      const mm = state.insights.model_metadata || {};
      const sb = mm.source_breakdown || {};
      const sbTxt = Object.entries(sb).map(([k, v]) => `${esc(k)}: ${v}`).join(' · ');
      if (mm.corpus_provenance === 'live_verified_google_maps_and_reddit') {
        provNote.innerHTML = `<strong>Review Corpus (Live Verified):</strong> ${mm.total_reviews_analyzed} real guest reviews (${sbTxt || 'Google Maps + Verified Reddit'}). Synthetic starter rows automatically graduated out once ≥150 live reviews were collected.`;
      } else {
        provNote.innerHTML = `<strong>Review Corpus:</strong> ${mm.total_reviews_analyzed} active reviews (${sbTxt || esc(mm.corpus_provenance)}). Automatically graduates to 100% live SerpApi Google Maps &amp; verified Reddit feedback once ≥150 real reviews accumulate.`;
      }
    }

    document.getElementById('headlines-list').innerHTML = (state.live.headlines || []).map(h => `
      <a class="headline-item" href="${esc(h.link)}" target="_blank" rel="noopener noreferrer">
        <strong>${esc(h.title)}</strong>
        <small>${esc(h.source || 'News RSS')} · ${esc(h.stream || '')} · ${esc((h.published || '').slice(0, 16))}</small>
      </a>`).join('') || '<p class="mono-sm">No cached headlines found.</p>';

    document.getElementById('official-sources-list').innerHTML = state.footfall.metadata.sources.map(s => `
      <li><a href="${s.url}" target="_blank" rel="noopener noreferrer">${s.name}</a> — ${s.scope}</li>`).join('');

    document.getElementById('btn-copy-ollama').addEventListener('click', () => {
      const txt = document.getElementById('ollama-cmd-block').textContent;
      navigator.clipboard?.writeText(txt);
      const b = document.getElementById('btn-copy-ollama');
      b.textContent = 'Copied!';
      setTimeout(() => { b.textContent = 'Copy command'; }, 1600);
    });
  }

  function downloadReport() {
    if (!state.reportMd) return;
    const blob = new Blob([state.reportMd], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `goa-tourism-report-${state.insights.report_month}.md`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  async function boot() {
    try {
      await loadData();
      document.getElementById('loading-banner').style.display = 'none';
      bindNavigation();
      renderOverview();
      renderDiagnostics();
      renderVenues();
      renderPipeline();
      GoaMap.init(state.venues, state.footfall, state.geojson, openDrawer);

      document.getElementById('drawer-close').addEventListener('click', closeDrawer);
      document.getElementById('drawer-backdrop').addEventListener('click', closeDrawer);
      document.addEventListener('keydown', e => { if (e.key === 'Escape') closeDrawer(); });
      document.getElementById('btn-download-report').addEventListener('click', downloadReport);
      document.getElementById('btn-download-report-2').addEventListener('click', downloadReport);

      const initialHash = location.hash.replace('#', '');
      if (['overview', 'heatmap', 'diagnostics', 'places', 'pipeline'].includes(initialHash)) {
        switchTab(initialHash);
      }
    } catch (err) {
      document.getElementById('loading-banner').textContent =
        `Could not load dashboard data (${err.message}). Serve via HTTP (e.g. python3 -m http.server 8000) or GitHub Pages.`;
    }
  }

  document.addEventListener('DOMContentLoaded', boot);
})();
