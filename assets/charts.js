/* Goa Tourism Pulse — Chart.js Visualization Suite */
window.GoaCharts = (function () {
  const instances = {};

  const PALETTE = {
    sea: '#0F3D46',
    teal: '#146C78',
    tealLight: 'rgba(20, 108, 120, 0.78)',
    laterite: '#C2593F',
    lateriteSoft: 'rgba(194, 89, 63, 0.22)',
    amber: '#C87E21',
    palm: '#267754',
    slate: '#6C8084',
    grid: 'rgba(15, 61, 70, 0.08)'
  };

  function destroy(key) {
    if (instances[key]) {
      instances[key].destroy();
      delete instances[key];
    }
  }

  function baseFont() {
    Chart.defaults.font.family = "'Plus Jakarta Sans', sans-serif";
    Chart.defaults.color = '#435B60';
  }

  function fmtLakhs(v) {
    if (v >= 10000000) return (v / 10000000).toFixed(2) + ' Cr';
    if (v >= 100000) return (v / 100000).toFixed(2) + ' L';
    if (v >= 1000) return (v / 1000).toFixed(1) + 'K';
    return String(v);
  }

  function renderAnnualArrivals(footfall, mode = 'stacked') {
    baseFont();
    destroy('annual');
    const ctx = document.getElementById('chart-annual-arrivals');
    if (!ctx) return;
    const rows = footfall.annual_series;
    const labels = rows.map(r => r.year === 2026 ? '2026*' : String(r.year));

    if (mode === 'foreign') {
      instances.annual = new Chart(ctx, {
        type: 'bar',
        data: {
          labels,
          datasets: [{
            label: 'Foreign Arrivals',
            data: rows.map(r => r.foreign),
            backgroundColor: rows.map(r => r.year === 2026 ? 'rgba(194, 89, 63, 0.85)' : PALETTE.amber),
            borderRadius: 6
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label: c => `Foreign: ${c.raw.toLocaleString()} (${fmtLakhs(c.raw)})`,
                afterLabel: c => rows[c.dataIndex].note
              }
            }
          },
          scales: {
            x: { grid: { display: false } },
            y: { grid: { color: PALETTE.grid }, ticks: { callback: v => fmtLakhs(v) } }
          }
        }
      });
      return;
    }

    instances.annual = new Chart(ctx, {
      type: 'bar',
      data: {
        labels,
        datasets: [
          {
            label: 'Domestic',
            data: rows.map(r => r.domestic),
            backgroundColor: rows.map(r => r.year === 2026 ? 'rgba(20, 108, 120, 0.72)' : PALETTE.sea),
            borderRadius: 4,
            stack: 'a'
          },
          {
            label: 'Foreign',
            data: rows.map(r => r.foreign),
            backgroundColor: PALETTE.amber,
            borderRadius: 4,
            stack: 'a'
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: { position: 'top', align: 'end', labels: { boxWidth: 11, usePointStyle: true } },
          tooltip: {
            callbacks: {
              label: c => `${c.dataset.label}: ${c.raw.toLocaleString()}`,
              footer: items => {
                const row = rows[items[0].dataIndex];
                return `Total: ${row.total.toLocaleString()} · ${row.note}`;
              }
            }
          }
        },
        scales: {
          x: { stacked: true, grid: { display: false } },
          y: { stacked: true, grid: { color: PALETTE.grid }, ticks: { callback: v => fmtLakhs(v) } }
        }
      }
    });
  }

  function renderRatingDrag(insights) {
    baseFont();
    destroy('drag');
    const ctx = document.getElementById('chart-rating-drag');
    if (!ctx) return;
    const topics = [...insights.topics].sort((a, b) => b.rating_drag_stars - a.rating_drag_stars);

    instances.drag = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: topics.map(t => t.title.replace(' & ', ' &\n')),
        datasets: [{
          label: 'Star Rating Drag',
          data: topics.map(t => t.rating_drag_stars),
          backgroundColor: topics.map((_, i) => i < 2 ? PALETTE.laterite : i < 4 ? PALETTE.amber : 'rgba(108, 128, 132, 0.72)'),
          borderRadius: 6,
          barThickness: 22
        }]
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: c => {
                const t = topics[c.dataIndex];
                return `−${t.rating_drag_stars.toFixed(3)}★ drag (${t.share_of_negative_pct}% of neg reviews, avg ${t.avg_topic_rating}★)`;
              }
            }
          }
        },
        scales: {
          x: {
            grid: { color: PALETTE.grid },
            ticks: { callback: v => `−${v.toFixed(2)}★` }
          },
          y: {
            grid: { display: false },
            ticks: { font: { size: 11, weight: '600' } }
          }
        }
      }
    });
  }

  function renderMonthlyPulse(footfall) {
    baseFont();
    destroy('monthly');
    const ctx = document.getElementById('chart-monthly-pulse');
    if (!ctx) return;
    const m = footfall.monthly_2025;

    instances.monthly = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: m.map(x => x.label),
        datasets: [
          {
            label: 'Domestic (Lakh)',
            data: m.map(x => +(x.domestic / 100000).toFixed(2)),
            backgroundColor: PALETTE.teal,
            borderRadius: 4,
            yAxisID: 'y'
          },
          {
            label: 'Foreign (Thousands)',
            data: m.map(x => +(x.foreign / 1000).toFixed(1)),
            type: 'line',
            borderColor: PALETTE.laterite,
            backgroundColor: PALETTE.laterite,
            tension: 0.35,
            borderWidth: 2.5,
            pointRadius: 3.5,
            yAxisID: 'y1'
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: { position: 'top', align: 'end', labels: { boxWidth: 11, usePointStyle: true } },
          tooltip: {
            callbacks: {
              afterBody: items => {
                const row = m[items[0].dataIndex];
                return [`Season: ${row.season}`, `Source: ${row.source}`];
              }
            }
          }
        },
        scales: {
          x: { grid: { display: false } },
          y: {
            grid: { color: PALETTE.grid },
            title: { display: true, text: 'Domestic (L)', font: { size: 10 } }
          },
          y1: {
            position: 'right',
            grid: { display: false },
            title: { display: true, text: 'Foreign (K)', font: { size: 10 } }
          }
        }
      }
    });
  }

  function renderEntryModes(footfall, mode = 'scheduled') {
    baseFont();
    destroy('entry');
    const ctx = document.getElementById('chart-entry-modes');
    if (!ctx) return;

    let labels, data, label, color, extraNote;
    if (mode === 'charter') {
      const rows = footfall.entry_modes.charter_flights;
      labels = rows.map(r => r.year);
      data = rows.map(r => r.passengers);
      label = 'Charter Foreign Pax';
      color = PALETTE.laterite;
      extraNote = i => `${rows[i].flights} charter flights`;
    } else if (mode === 'cruises') {
      const rows = footfall.entry_modes.cruises;
      labels = rows.map(r => r.year);
      data = rows.map(r => r.total_passengers);
      label = 'Cruise Passengers';
      color = PALETTE.palm;
      extraNote = i => `${rows[i].vessels} cruise vessels`;
    } else {
      const rows = footfall.entry_modes.scheduled_intl_flights;
      labels = rows.map(r => r.year);
      data = rows.map(r => r.passengers);
      label = 'Scheduled Intl Flight Pax';
      color = PALETTE.sea;
      extraNote = i => `${rows[i].flights} intl flights · ${rows[i].note}`;
    }

    instances.entry = new Chart(ctx, {
      type: 'line',
      data: {
        labels,
        datasets: [{
          label,
          data,
          borderColor: color,
          backgroundColor: color + '22',
          fill: true,
          tension: 0.32,
          borderWidth: 2.5,
          pointRadius: 4.5,
          pointBackgroundColor: '#fff',
          pointBorderColor: color,
          pointBorderWidth: 2
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: c => `${label}: ${c.raw.toLocaleString()}`,
              afterLabel: c => extraNote(c.dataIndex)
            }
          }
        },
        scales: {
          x: { grid: { display: false } },
          y: { grid: { color: PALETTE.grid }, ticks: { callback: v => fmtLakhs(v) } }
        }
      }
    });
  }

  function renderWaterQuality(footfall) {
    baseFont();
    destroy('water');
    const ctx = document.getElementById('chart-water-quality');
    if (!ctx) return;
    const rows = footfall.gspcb_water_quality.beaches;

    instances.water = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: rows.map(r => r.beach),
        datasets: [{
          label: 'Failed Monthly Tests (out of 12)',
          data: rows.map(r => r.failed_months),
          backgroundColor: rows.map(r => r.risk === 'High' ? PALETTE.laterite : PALETTE.amber),
          borderRadius: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: c => `${c.raw}/12 monthly tests failed (${rows[c.dataIndex].zone})`,
              afterLabel: c => `Risk tier: ${rows[c.dataIndex].risk}`
            }
          }
        },
        scales: {
          x: { grid: { display: false } },
          y: {
            max: 12,
            grid: { color: PALETTE.grid },
            ticks: { stepSize: 2, callback: v => `${v}/12` }
          }
        }
      }
    });
  }

  function renderTopicTimeline(insights) {
    baseFont();
    destroy('topicTime');
    const ctx = document.getElementById('chart-topic-timeline');
    if (!ctx) return;
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    const colors = ['#C2593F', '#0F3D46', '#C87E21', '#146C78', '#267754', '#7C6D63'];

    instances.topicTime = new Chart(ctx, {
      type: 'line',
      data: {
        labels: months,
        datasets: insights.topics.map((t, idx) => ({
          label: t.title.split(' & ')[0],
          data: t.monthly_mentions,
          borderColor: colors[idx % colors.length],
          backgroundColor: colors[idx % colors.length],
          borderWidth: idx < 2 ? 2.6 : 1.8,
          tension: 0.35,
          pointRadius: 2.5
        }))
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: { position: 'top', labels: { boxWidth: 10, usePointStyle: true, font: { size: 11 } } }
        },
        scales: {
          x: { grid: { display: false } },
          y: {
            grid: { color: PALETTE.grid },
            title: { display: true, text: 'Critical review mentions', font: { size: 10 } }
          }
        }
      }
    });
  }

  return {
    renderAnnualArrivals,
    renderRatingDrag,
    renderMonthlyPulse,
    renderEntryModes,
    renderWaterQuality,
    renderTopicTimeline,
    fmtLakhs
  };
})();
