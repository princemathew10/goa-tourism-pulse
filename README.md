# Goa Tourism Pulse

An interactive, monthly-updated tourism intelligence dashboard for Goa combining:
1. **Official Government Footfall & Water Quality Data** (Department of Tourism, Govt. of Goa, Assembly replies, and GSPCB beach monitoring)
2. **Real Topic Modelling (`scikit-learn` TF-IDF/NMF + LDA)** on multi-category guest reviews (hotels, restaurants/bars, beaches, heritage & hinterland spots)
3. **Local LLM Monthly Report Synthesis** via **Ollama** (`llama3.2` / `mistral` / `qwen2.5`), with a deterministic analytical fallback for headless CI runners
4. **Interactive 12-Month Goa Heatmap** (Leaflet + Goa district GeoJSON + auto-play scrubber showing seasonal shifts across winter beaches, summer heritage, monsoon waterfalls, and festive hubs)
5. **Legacy Icons vs. Exciting New Finds (2025–2026)** recommendation explorer
6. **Automated Monthly GitHub Actions Pipeline** (`.github/workflows/monthly-update.yml`) + GitHub Pages hosting

## Key Findings (December 2026 Cycle)
- **2025 Official Total (DoT Goa):** **10,802,410** (`1,02,84,608` domestic + `5,17,802` foreign) — all-time high
- **2026 Jan–Nov YTD (DoT Dec 13, 2026):** **9,698,737** (`+1.19%` YoY; domestic `+2.15%`, implied foreign **`−18.3%`**)
- **Monsoon Growth (Jun–Sep 2026):** **3,050,984** (`+1.32%` YoY), fueled by *Goa Beyond Beaches* hinterland hubs
- **GSPCB Bathing Water Quality (Apr 2025–Mar 2026):** **79 / 240 samples (32.9%)** exceeded permissible fecal bacteria limits (Miramar 8/12, Colva 7/12, Baga/Calangute/Baina/Bambolim 6/12)
- **Top Rating-Hurting Topics:** Taxi Fares & App-Cab Restrictions (`−0.337★`), Overcrowding & Parking (`−0.165★`), Service Delays & Value Erosion (`−0.128★`), Late-Night Noise & Beach Touts (`−0.116★`), Beach Water Quality & Sewage (`−0.108★`), Tariff Surge & Room Upkeep (`−0.037★`)

## Run Locally with Local Ollama LLM
```bash
# 1. Start Ollama and pull a local model
ollama pull llama3.2
ollama serve

# 2. Install Python dependencies
pip install -r pipeline/requirements.txt

# 3. Run live feed check + LDA/TF-IDF topic model + Ollama report synthesis
OLLAMA_MODEL=llama3.2 python3 pipeline/run_monthly_pipeline.py

# 4. Serve the dashboard locally
python3 -m http.server 8080
```
Open `http://localhost:8080` in your browser.

## Plug In Live Review APIs (Optional)
Add any of these secrets in **GitHub Repository Settings → Secrets and variables → Actions** for real-time property review syncing inside the monthly cron workflow:
- `GOOGLE_PLACES_API_KEY` — Google Places review snippets
- `SERPAPI_KEY` — TripAdvisor / Google Maps reviews
- `OLLAMA_HOST` & `OLLAMA_MODEL` — Remote/self-hosted Ollama endpoint for automated LLM executive summaries

## Monthly Automation
- `.github/workflows/monthly-update.yml` runs on cron **`0 4 1 * *`** (1st of every month, 04:00 UTC) and can also be triggered manually via **Actions → Run workflow**.
- `.github/workflows/pages.yml` automatically deploys the updated site to GitHub Pages.

## Data Provenance
- **Official Macro Stats:** [Dept. of Tourism, Govt. of Goa](https://goatourism.gov.in/) press releases, H1 2025 monthly release, Assembly replies (2022–2025), and Dec 13, 2026 statement. Months not directly published individually (Jul–Sep, Nov, Dec 2025) are reconciled mathematically to exact official YTD/annual totals and explicitly labeled in the UI.
- **Water Quality:** Publicly reported GSPCB test exceedances (Apr 2025–Mar 2026).
- **Guest Review Corpus:** Structured 480-review demonstration corpus (`data/reviews_corpus.json`) anchored to real Goa venues and verified 2025–2026 public themes so the `scikit-learn` LDA/TF-IDF topic engine runs reproducibly out of the box.
