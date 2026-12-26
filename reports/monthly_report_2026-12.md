# Goa Tourism Pulse — Monthly Review & Footfall Intelligence Report
**Report Cycle:** 2026-12  |  **Generated:** 2026-12-26T17:49:17Z  |  **Synthesis Engine:** `analytical_fallback`

## Executive Verdict
Goa achieved a record 10.80M arrivals in 2025 and reached 9.70M through Nov 2026 (+1.19% YoY), yet implied foreign arrivals contracted 18.3% — directly echoing guest-review frustration around Taxi Fares & App-Cab Restrictions (−0.337★), Overcrowding, Traffic & Parking (−0.165★), and Service Delays & Value Erosion (−0.128★). Meanwhile, official GSPCB testing recorded 79/240 coastal water-quality exceedances (32.9%), creating sharp brand separation between slipping mass beaches (Baga, Calangute, Colva, Miramar) and rising Blue Flag / culinary stars (Morjim, Galgibaga, Boilermaker, Kesar Bagh, Pincode Bungalow, and the Partagali & Mayem hinterland circuits). Immediate 30-day priority: enforce fixed QR taxi rates at GOX/GOI and beach gates, deploy live GSPCB bathing-status boards, and push transparent seafood/tariff pricing ahead of the peak December–February window.

## 1. Official Government Footfall Snapshot
- **2025 Full Year (DoT Goa):** 10,802,410 total (10,284,608 domestic + 517,802 foreign, +3.78% YoY)
- **2026 Jan–Nov YTD (DoT Dec 13, 2026):** 9,698,737 total (+1.19% YoY) | Domestic: 9,331,314 (+2.15%) | Implied Foreign: 367,423 (-18.31% YoY)
- **Monsoon Jun–Sep 2026:** 3,050,984 (+1.32% YoY)
- **GSPCB Beach Water Quality (Apr 2025 – Mar 2026):** 79/240 samples (32.9%) exceeded bathing limits

## 2. Topic Modelling: What's Hurting Ratings
Models: NMF (TF-IDF, 1–2 n-grams), LDA (CountVectorizer, batch VB) · Reviews analyzed: **480** (160 critical ≤3★) · Avg rating: **3.77★** vs 4.65★ benchmark (LDA perplexity: 178.7)

| Rank | Topic | Neg Share | Rating Drag | Avg ★ | Owner | Priority |
| :--- | :--- | ---: | ---: | ---: | :--- | :--- |
| 1 | **Taxi Fares & App-Cab Restrictions** | 32.5% | −0.337★ | 1.54 | Transport Dept / Taxi Unions / Airports | Critical |
| 2 | **Overcrowding, Traffic & Parking** | 22.5% | −0.165★ | 2.44 | Traffic Police / Local Panchayats / GTDC | High |
| 3 | **Service Delays & Value Erosion** | 16.9% | −0.128★ | 2.37 | Restaurants / Beach Shacks / NRAI Goa | High |
| 4 | **Late-Night Noise & Beach Touts** | 13.1% | −0.116★ | 2.0 | District Administration / Tourist Police | Medium |
| 5 | **Beach Water Quality & Sewage** | 10.6% | −0.108★ | 1.59 | GSPCB / Municipalities / Beach Management | Critical |
| 6 | **Tariff Surge, Mould & Room Upkeep** | 4.4% | −0.037★ | 2.14 | Hoteliers / Homestay Operators / OTAs | High |

## 3. Recommended Fixes by Issue

### Taxi Fares & App-Cab Restrictions (−0.337★ drag)
*NMF keywords:* `local, cab, app, meter, arrange, 45 arrange, alternate cab`  
*LDA keywords:* `local, cab, meter, app, travel, costs`
- [ ] Mandate app-based taxi kiosks (GoaMiles + open mobility API) inside all major beach zones, Mopa (GOX), and Dabolim (GOI) exits.
- [ ] Publish QR-verifiable fixed-rate zone cards at every hotel concierge and tourist shack with direct 1364 helpline escalation.
- [ ] License multi-stop shared airport shuttles linking GOX → Siolim/Assagao/Anjuna/Calangute and GOI → South Goa resorts.

### Overcrowding, Traffic & Parking (−0.165★ drag)
*NMF keywords:* `traffic, entry, lane, parking, bumper, chaotic, transform`  
*LDA keywords:* `traffic, entry, lane, parking, chaotic, timed`
- [ ] Introduce park-and-ride EV shuttles for Calangute–Baga, Fontainhas, Parra Palm Road, and Dudhsagar jeep counters during peak weekends.
- [ ] Shift Dudhsagar jeep bookings to timed digital QR slots with shaded waiting bays and transparent posted pricing.
- [ ] Build clean, solar-lit public restrooms and hydration stations at Old Goa heritage plazas and Partagali Mutt.

### Service Delays & Value Erosion (−0.128★ drag)
*NMF keywords:* `table, dining, steep, hospitality, service, pricing, arrives`  
*LDA keywords:* `dining, table, steep, hospitality, service, pricing`
- [ ] Enforce printed seafood market-rate menus before table order with zero surprise cover charges on casual beach shacks.
- [ ] Roll out SMS/WhatsApp waitlist paging at high-demand legacy icons (Britto's, Martin's Corner, Ritz Classic, Thalassa) to curb walk-in friction.
- [ ] Invest in seasonal hospitality training to retain skilled F&B crews year-round rather than scrambling every November.

### Late-Night Noise & Beach Touts (−0.116★ drag)
*NMF keywords:* `hawkers, aggressive, touts, tourist police, tourist, visible, balance`  
*LDA keywords:* `touts, aggressive, hawkers, balance, visible, tourist`
- [ ] Install IoT decibel loggers along Anjuna, Vagator, and Baga cliff zones tied to automated 10 PM outdoor sound compliance alerts.
- [ ] Zone designated licensed water-sports & artisan kiosks to stop roaming touting on family stretches (Calangute, Baga, Colva).
- [ ] Maintain visible Tourist Police beach patrols + QR 1364 signage every 250m for quick dispute resolution.

### Beach Water Quality & Sewage (−0.108★ drag)
*NMF keywords:* `fell, swimming, needs, upgrading, urgently needs, unwell, swim treatment`  
*LDA keywords:* `fell, needs, upgrading, unwell, swim, swimming`
- [ ] Prioritize interceptor sewage drains & mini-STPs at Miramar (8/12 failed), Colva (7/12), Baga, Calangute, Baina, and Bambolim (6/12).
- [ ] Publish live monthly GSPCB water-safety color badges directly on beach boards and tourism portals (like Blue Flag transparency).
- [ ] Replicate Morjim & Galgibaga Blue Flag waste protocols across the top 12 high-footfall beaches with shack-linked plastic audits.

### Tariff Surge, Mould & Room Upkeep (−0.037★ drag)
*NMF keywords:* `room, check, peak, urgently, sharply, rates, disappointed`  
*LDA keywords:* `room, check, high, match, did, upkeep`
- [ ] Deploy pre-monsoon & post-monsoon anti-fungal waterproofing, dehumidifier checklists, and UV AC coil servicing across mid-scale rooms.
- [ ] Eliminate opaque mandatory gala dinner add-ons; bundle airport pickup or late checkout to defend ADR against Vietnam/Sri Lanka.
- [ ] Add staggered mobile pre-check-in and WhatsApp concierge to cut peak flight-bank lobby queues under 8 minutes.

## 4. Top Recommended Places
### Legacy Icons
- **Taj Exotica Resort & Spa** (South Goa · Hotel) — 4.8★ · 56-acre Mediterranean-Goan estate on Benaulim Beach
- **Palolem Beach** (South Goa · Beach) — 4.7★ · Crescent bay, kayaking, silent discos & eco-huts
- **Taj Fort Aguada Resort & Spa** (North Goa · Hotel) — 4.7★ · Goa's original 1974 heritage cliffside resort at Sinquerim
- **Holiday Inn Resort Goa (IHG)** (South Goa · Hotel) — 4.7★ · Direct Mobor Beach access & strong kids/family hospitality
- **Morjim Beach (Blue Flag)** (North Goa · Beach) — 4.6★ · Blue Flag sands, Olive Ridley nesting, serene sundowners

### Exciting New Finds (2025–2026)
- **Partagali Mutt Spiritual Circuit** (South Goa · Heritage & Nature) — 4.8★ (+0.7★ trend) · 77-ft Lord Ram statue unveiled 2025 at Shree Samsthan Gokarna Mutt
- **Galgibaga Beach (Blue Flag)** (South Goa · Beach) — 4.8★ (+0.5★ trend) · Protected turtle sanctuary, empty golden sands, zero touts
- **Pincode Bungalow** (North Goa · Restaurant) — 4.7★ (+0.5★ trend) · Chef Kunal Kapur's regional Indian bungalow with three moods
- **Gateway Goa, Palolem (IHCL)** (South Goa · Hotel) — 4.7★ (+0.5★ trend) · New design-forward Taj InnerCircle hotel near Rajbaga & Palolem
- **Chorla Ghats & Netravali Sanctuary** (Hinterland · Heritage & Nature) — 4.7★ (+0.5★ trend) · Misty Western Ghats biodiversity, bubble lake & eco-homestays
- **Jugnu** (North Goa · Restaurant) — 4.7★ (+0.4★ trend) · Regional micro-bar & garden dining in Bairo Alto

---
*Data provenance: Official arrivals & infrastructure from Dept. of Tourism, Govt. of Goa (`goatourism.gov.in`) and GSPCB. Review corpus is structured sample data modeled on verified 2025–2026 public signals; swap in live Google Places / OTA CSV data anytime via `pipeline/fetch_live_sources.py`.*