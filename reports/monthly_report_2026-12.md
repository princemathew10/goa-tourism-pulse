# Goa Tourism Pulse — Monthly Review & Footfall Intelligence Report
**Report Cycle:** 2026-12  |  **Generated:** 2026-12-26T19:04:22Z  |  **Synthesis Engine:** `analytical_fallback`

## Executive Verdict
Goa achieved a record 10.80M arrivals in 2025 and reached 9.70M through Nov 2026 (+1.19% YoY), yet implied foreign arrivals contracted 18.3% — directly echoing guest-review feedback (n=480, avg 3.85★) frustration around Taxi Fares & App-Cab Restrictions (−0.367★), Overcrowding, Traffic & Parking (−0.185★), Late-Night Noise & Beach Touts (−0.097★). Meanwhile, official GSPCB testing recorded 79/240 coastal water-quality exceedances (32.9%), creating sharp brand separation between slipping mass beaches (Baga, Calangute, Colva, Miramar) and rising Blue Flag / culinary stars (Morjim, Galgibaga, Boilermaker, Kesar Bagh, Pincode Bungalow, and the Partagali & Mayem hinterland circuits). Latest monitored signal: “Goa not chasing numbers, for volume go to Vietnam, Thailand, says Khaunte - ETHospitalityWorld”. Immediate 30-day priority: enforce fixed QR taxi rates at GOX/GOI and beach gates, deploy live GSPCB bathing-status boards, and push transparent seafood/tariff pricing.

## 1. Official Government Footfall Snapshot
- **2025 Full Year (DoT Goa):** 10,802,410 total (10,284,608 domestic + 517,802 foreign, +3.78% YoY)
- **2026 Jan–Nov YTD (DoT Dec 13, 2026):** 9,698,737 total (+1.19% YoY) | Domestic: 9,331,314 (+2.15%) | Implied Foreign: 367,423 (-18.31% YoY)
- **Monsoon Jun–Sep 2026:** 3,050,984 (+1.32% YoY)
- **GSPCB Beach Water Quality (Apr 2025 – Mar 2026):** 79/240 samples (32.9%) exceeded bathing limits

## 2. Topic Modelling: What's Hurting Ratings
Models: NMF (TF-IDF, 1–2 n-grams), LDA (CountVectorizer, batch VB) · Reviews analyzed: **480** (148 critical ≤3★) · Avg rating: **3.85★** vs 4.65★ benchmark (LDA perplexity: 161.3)
Source breakdown: Structured Corpus (modeled on 2025–2026 public themes): 480

| Rank | Topic | Neg Share | Rating Drag | Avg ★ | Owner | Priority |
| :--- | :--- | ---: | ---: | ---: | :--- | :--- |
| 1 | **Taxi Fares & App-Cab Restrictions** | 40.5% | −0.367★ | 1.72 | Transport Dept / Taxi Unions / Airports | Critical |
| 2 | **Overcrowding, Traffic & Parking** | 27.7% | −0.185★ | 2.49 | Traffic Police / Local Panchayats / GTDC | High |
| 3 | **Late-Night Noise & Beach Touts** | 12.2% | −0.097★ | 2.06 | District Administration / Tourist Police | Medium |
| 4 | **Service Delays & Value Erosion** | 10.8% | −0.090★ | 1.94 | Restaurants / Beach Shacks / NRAI Goa | High |
| 5 | **Beach Water Quality & Sewage** | 6.1% | −0.052★ | 1.89 | GSPCB / Municipalities / Beach Management | Critical |
| 6 | **Tariff Surge, Mould & Room Upkeep** | 2.7% | −0.018★ | 2.5 | Hoteliers / Homestay Operators / OTAs | High |

## 3. Recommended Fixes by Issue

### Taxi Fares & App-Cab Restrictions (−0.343★ drag)
*NMF keywords:* `local, cab, app, meter, arrange alternate, arrange, alternate cab`  
*LDA keywords:* `local, cab, app, meter, alternate, arrange`
- [ ] Mandate app-based taxi kiosks (GoaMiles + open mobility API) inside all major beach zones, Mopa (GOX), and Dabolim (GOI) exits.
- [ ] Publish QR-verifiable fixed-rate zone cards at every hotel concierge and tourist shack with direct 1364 helpline escalation.
- [ ] License multi-stop shared airport shuttles linking GOX → Siolim/Assagao/Anjuna/Calangute and GOI → South Goa resorts.

### Overcrowding, Traffic & Parking (−0.197★ drag)
*NMF keywords:* `traffic, lane, chaotic, entry, parking, compared, congested`  
*LDA keywords:* `traffic, chaotic, lane, entry, parking, corners`
- [ ] Introduce park-and-ride EV shuttles for Calangute–Baga, Fontainhas, Parra Palm Road, and Dudhsagar jeep counters during peak weekends.
- [ ] Shift Dudhsagar jeep bookings to timed digital QR slots with shaded waiting bays and transparent posted pricing.
- [ ] Build clean, solar-lit public restrooms and hydration stations at Old Goa heritage plazas and Partagali Mutt.

### Late-Night Noise & Beach Touts (−0.097★ drag)
*NMF keywords:* `hawkers, tourist police, decibel, tourist, restore balance, police, monitors visible`  
*LDA keywords:* `hawkers, aggressive, visible, decibel, monitors, restore`
- [ ] Install IoT decibel loggers along Anjuna, Vagator, and Baga cliff zones tied to automated 10 PM outdoor sound compliance alerts.
- [ ] Zone designated licensed water-sports & artisan kiosks to stop roaming touting on family stretches (Calangute, Baga, Colva).
- [ ] Maintain visible Tourist Police beach patrols + QR 1364 signage every 250m for quick dispute resolution.

### Service Delays & Value Erosion (−0.080★ drag)
*NMF keywords:* `hospitality, service, staff, table, weekend, tables, tables waiting`  
*LDA keywords:* `hospitality, service, hour, tables, table, staff`
- [ ] Enforce printed seafood market-rate menus before table order with zero surprise cover charges on casual beach shacks.
- [ ] Roll out SMS/WhatsApp waitlist paging at high-demand legacy icons (Britto's, Martin's Corner, Ritz Classic, Thalassa) to curb walk-in friction.
- [ ] Invest in seasonal hospitality training to retain skilled F&B crews year-round rather than scrambling every November.

### Beach Water Quality & Sewage (−0.071★ drag)
*NMF keywords:* `taps foul, foul, foul smell, taps, overflowing bins, restrooms broken, bins`  
*LDA keywords:* `taps, entrance, broken, bins, smell, quality`
- [ ] Prioritize interceptor sewage drains & mini-STPs at Miramar (8/12 failed), Colva (7/12), Baga, Calangute, Baina, and Bambolim (6/12).
- [ ] Publish live monthly GSPCB water-safety color badges directly on beach boards and tourism portals (like Blue Flag transparency).
- [ ] Replicate Morjim & Galgibaga Blue Flag waste protocols across the top 12 high-footfall beaches with shack-linked plastic audits.

### Tariff Surge, Mould & Room Upkeep (−0.020★ drag)
*NMF keywords:* `room, weak, hot, peak, needs, urgently, better`  
*LDA keywords:* `room, weak, upkeep, older, 5500, high`
- [ ] Deploy pre-monsoon & post-monsoon anti-fungal waterproofing, dehumidifier checklists, and UV AC coil servicing across mid-scale rooms.
- [ ] Eliminate opaque mandatory gala dinner add-ons; bundle airport pickup or late checkout to defend ADR against Vietnam/Sri Lanka.
- [ ] Add staggered mobile pre-check-in and WhatsApp concierge to cut peak flight-bank lobby queues under 8 minutes.

## 4. Top Recommended Places
### Legacy Icons
- **Taj Exotica Resort & Spa** (South Goa · Hotel) — 4.8★ · 56-acre Mediterranean-Goan estate on Benaulim Beach
- **The St. Regis Goa Resort** (South Goa · Hotel) — 4.8★ · 49-acre riverside lagoon sanctuary at Mobor tip
- **Ahilya by the Sea (Nerul)** (North Goa · Hotel) — 4.8★ · Art-filled 9-room seafront estate overlooking Dolphin Bay
- **Palolem Beach** (South Goa · Beach) — 4.7★ · Crescent bay, kayaking, silent discos & eco-huts
- **Taj Fort Aguada Resort & Spa** (North Goa · Hotel) — 4.7★ · Goa's original 1974 heritage cliffside resort at Sinquerim

### Exciting New Finds (2025–2026)
- **PAS Specialty Coffee** (South Goa · Restaurant) — 4.9★ (+0.5★ trend) · 4.9★ minimalist espresso bar & remote-work sanctuary
- **Javi Cafe (Patnem)** (South Goa · Restaurant) — 4.9★ (+0.5★ trend) · Mediterranean mezze, flatbreads & cozy Patnem garden
- **Partagali Mutt Spiritual Circuit** (South Goa · Heritage & Nature) — 4.8★ (+0.7★ trend) · 77-ft Lord Ram statue unveiled 2025 at Shree Samsthan Gokarna Mutt
- **Galgibaga Beach (Blue Flag)** (South Goa · Beach) — 4.8★ (+0.5★ trend) · Protected turtle sanctuary, empty golden sands, zero touts
- **Brij Paraiso (Saligao)** (North Goa · Hotel) — 4.8★ (+0.5★ trend) · 2025 restored Indo-Portuguese boutique villa sanctuary
- **Tambdi Surla Mahadev Temple** (Hinterland · Heritage & Nature) — 4.8★ (+0.4★ trend) · 12th-century carved basalt temple — Goa's oldest surviving monument

---
*Data provenance: Official arrivals & infrastructure from Dept. of Tourism, Govt. of Goa (`goatourism.gov.in`) and GSPCB. Active review corpus (`structured_corpus_modeled_on_verified_2025_2026_themes` — Structured Corpus (modeled on 2025–2026 public themes): 480). Set `SERPAPI_KEY` to ingest live Google Maps & verified Reddit reviews automatically; synthetic starter rows graduate out automatically at >= 150 real reviews.*