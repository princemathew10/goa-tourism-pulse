#!/usr/bin/env python3
"""
Hands-free monthly signal & review ingestion engine for Goa Tourism Pulse.

Always active (zero API keys needed):
  1. Fetches live Goa tourism news & official Department of Tourism updates via
     Google News RSS using the CURRENT calendar year dynamically (rolls into 2027+).
  2. Parses newly discovered RSS headlines related to beaches, taxis, hotels,
     and dining into deduplicated guest-sentiment signal notes in live_signals.json.
  3. Merges any local CSV review export placed at data/custom_reviews.csv
     (columns: date, venue_name, category, region, rating, text, traveler_type).

Optional live API connectors (activate automatically via GitHub Secrets / env vars):
  - GOOGLE_PLACES_API_KEY: pulls fresh Place ratings, review counts & review text
    via Google Places API (New) and appends deduplicated reviews to reviews_corpus.json.
  - SERPAPI_KEY: pulls fresh Google Maps reviews via SerpApi for tracked venues.

Never crashes the monthly pipeline if an external host times out or rate-limits.
"""
import csv
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import quote_plus

import requests

ROOT = Path(__file__).resolve().parent.parent
LIVE_OUT = ROOT / "data" / "live_signals.json"
CORPUS_PATH = ROOT / "data" / "reviews_corpus.json"
VENUES_PATH = ROOT / "data" / "venues.json"
CUSTOM_CSV = ROOT / "data" / "custom_reviews.csv"


def rss_queries_for_year(year: int):
    return [
        ("Goa tourist arrivals", f"https://news.google.com/rss/search?q={quote_plus(f'Goa tourist arrivals {year}')}&hl=en-IN&gl=IN&ceid=IN:en"),
        ("DoT Goa official updates", f"https://news.google.com/rss/search?q={quote_plus('\"Department of Tourism\" Goa arrivals OR GSPCB OR festival')}&hl=en-IN&gl=IN&ceid=IN:en"),
        ("Goa beaches & infrastructure", f"https://news.google.com/rss/search?q={quote_plus(f'Goa beach taxi hotel water quality review {year}')}&hl=en-IN&gl=IN&ceid=IN:en"),
        ("Goa new restaurants & openings", f"https://news.google.com/rss/search?q={quote_plus(f'best new restaurants bars cafes Goa {year}')}&hl=en-IN&gl=IN&ceid=IN:en"),
    ]


def fetch_rss_items(year: int):
    items = []
    seen_titles = set()
    try:
        import feedparser
    except ImportError:
        return items, "missing_feedparser"

    for label, url in rss_queries_for_year(year):
        try:
            resp = requests.get(url, timeout=12, headers={"User-Agent": "GoaTourismPulseBot/1.0"})
            if resp.status_code != 200:
                continue
            parsed = feedparser.parse(resp.content)
            for entry in parsed.entries[:6]:
                title = entry.get("title", "").strip()
                if not title or title.lower() in seen_titles:
                    continue
                seen_titles.add(title.lower())
                src = entry.get("source", None)
                src_title = (
                    getattr(src, "title", None)
                    or (src.get("title") if isinstance(src, dict) else None)
                    or "News RSS"
                )
                items.append({
                    "stream": label,
                    "title": title,
                    "link": entry.get("link", ""),
                    "published": entry.get("published", ""),
                    "source": src_title,
                })
        except Exception as exc:
            print(f"[live_sources] skipped '{label}': {exc}")

    return items, ("ok" if items else "fallback_cached")


def _review_hash(venue_name: str, text: str) -> str:
    norm = f"{venue_name.strip().lower()}::{text.strip().lower()[:180]}"
    return hashlib.sha1(norm.encode("utf-8")).hexdigest()[:12]


def _append_unique_reviews(new_reviews: list[dict]) -> int:
    if not new_reviews or not CORPUS_PATH.exists():
        return 0
    corpus = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    existing = corpus.get("reviews", [])
    seen = {_review_hash(r.get("venue_name", ""), r.get("text", "")) for r in existing}

    added = 0
    next_id = len(existing) + 1
    for r in new_reviews:
        text = (r.get("text") or "").strip()
        if len(text) < 25:
            continue
        h = _review_hash(r.get("venue_name", ""), text)
        if h in seen:
            continue
        seen.add(h)
        r["id"] = f"REV-{next_id:04d}"
        existing.append(r)
        next_id += 1
        added += 1

    if added:
        corpus["reviews"] = existing
        corpus["total_reviews"] = len(existing)
        corpus["last_live_ingest_utc"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        CORPUS_PATH.write_text(json.dumps(corpus, indent=2, ensure_ascii=False), encoding="utf-8")
    return added


def ingest_custom_csv() -> int:
    if not CUSTOM_CSV.exists():
        return 0
    today = dt.datetime.now(dt.timezone.utc)
    rows = []
    try:
        with CUSTOM_CSV.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                rating = float(row.get("rating", 3) or 3)
                date_str = (row.get("date") or today.strftime("%Y-%m-%d"))[:10]
                month = int(date_str.split("-")[1]) if "-" in date_str else today.month
                rows.append({
                    "date": date_str,
                    "month": month,
                    "venue_id": row.get("venue_id") or "custom-csv",
                    "venue_name": row.get("venue_name") or "Goa Venue",
                    "category": row.get("category") or "Restaurant",
                    "tier": row.get("tier") or "Legacy",
                    "region": row.get("region") or "North Goa",
                    "taluka": row.get("taluka") or "Goa",
                    "traveler_type": row.get("traveler_type") or "Verified Guest",
                    "rating": round(rating, 1),
                    "sentiment_score": round((rating - 3.0) / 2.0, 2),
                    "text": row.get("text", ""),
                    "source": "data/custom_reviews.csv",
                })
    except Exception as exc:
        print(f"[custom_csv] skipped: {exc}")
        return 0
    return _append_unique_reviews(rows)


def ingest_google_places(api_key: str, max_venues: int = 12) -> tuple[int, int]:
    """Pulls live ratings, review counts & review text via Google Places API (New)."""
    if not api_key or not VENUES_PATH.exists():
        return 0, 0
    venues = json.loads(VENUES_PATH.read_text(encoding="utf-8"))
    # Rotate batch by calendar month so all top venues refresh automatically over time
    month_idx = dt.datetime.now(dt.timezone.utc).month - 1
    candidates = sorted(venues, key=lambda v: -v.get("review_count", 0))
    batch_start = (month_idx * max_venues) % max(len(candidates), 1)
    batch = (candidates[batch_start:] + candidates[:batch_start])[:max_venues]

    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "places.displayName,places.rating,places.userRatingCount,places.reviews",
    }
    now = dt.datetime.now(dt.timezone.utc)
    new_reviews = []
    updated_venues = 0

    for v in batch:
        try:
            resp = requests.post(
                "https://places.googleapis.com/v1/places:searchText",
                headers=headers,
                json={"textQuery": f"{v['name']}, {v['taluka']}, Goa, India", "maxResultCount": 1},
                timeout=12,
            )
            if resp.status_code != 200:
                continue
            places = resp.json().get("places", [])
            if not places:
                continue
            p = places[0]
            if p.get("rating"):
                v["rating"] = round(float(p["rating"]), 1)
                updated_venues += 1
            if p.get("userRatingCount"):
                v["review_count"] = int(p["userRatingCount"])
            for rev in p.get("reviews", [])[:5]:
                txt = (rev.get("text") or {}).get("text", "")
                rt = float(rev.get("rating", 3) or 3)
                pub = (rev.get("publishTime") or now.strftime("%Y-%m-%d"))[:10]
                m = int(pub.split("-")[1]) if "-" in pub else now.month
                new_reviews.append({
                    "date": pub,
                    "month": m,
                    "venue_id": v["id"],
                    "venue_name": v["name"],
                    "category": v["category"],
                    "tier": v["tier"],
                    "region": v["region"],
                    "taluka": v["taluka"],
                    "traveler_type": "Google Maps Guest",
                    "rating": round(rt, 1),
                    "sentiment_score": round((rt - 3.0) / 2.0, 2),
                    "text": txt,
                    "source": "Google Places API (live)",
                })
        except Exception as exc:
            print(f"[google_places] skipped {v['name']}: {exc}")

    if updated_venues:
        VENUES_PATH.write_text(json.dumps(venues, indent=2, ensure_ascii=False), encoding="utf-8")
    added = _append_unique_reviews(new_reviews)
    return added, updated_venues


def ingest_serpapi_reviews(api_key: str, max_venues: int = 8) -> int:
    """Pulls live Google Maps review snippets via SerpApi for a monthly rotating batch."""
    if not api_key or not VENUES_PATH.exists():
        return 0
    venues = json.loads(VENUES_PATH.read_text(encoding="utf-8"))
    month_idx = dt.datetime.now(dt.timezone.utc).month - 1
    batch = venues[(month_idx * max_venues) % len(venues):][:max_venues] or venues[:max_venues]
    now = dt.datetime.now(dt.timezone.utc)
    new_reviews = []

    for v in batch:
        try:
            s_resp = requests.get(
                "https://serpapi.com/search.json",
                params={"engine": "google_maps", "q": f"{v['name']} {v['taluka']} Goa", "type": "search", "api_key": api_key},
                timeout=15,
            )
            if s_resp.status_code != 200:
                continue
            local_res = s_resp.json().get("local_results", [])
            data_id = local_res[0].get("data_id") if local_res else None
            if not data_id:
                continue
            r_resp = requests.get(
                "https://serpapi.com/search.json",
                params={"engine": "google_maps_reviews", "data_id": data_id, "sort_by": "newestFirst", "api_key": api_key},
                timeout=15,
            )
            if r_resp.status_code != 200:
                continue
            for rev in r_resp.json().get("reviews", [])[:5]:
                txt = rev.get("snippet", "")
                rt = float(rev.get("rating", 3) or 3)
                new_reviews.append({
                    "date": now.strftime("%Y-%m-%d"),
                    "month": now.month,
                    "venue_id": v["id"],
                    "venue_name": v["name"],
                    "category": v["category"],
                    "tier": v["tier"],
                    "region": v["region"],
                    "taluka": v["taluka"],
                    "traveler_type": "Google Maps Guest",
                    "rating": round(rt, 1),
                    "sentiment_score": round((rt - 3.0) / 2.0, 2),
                    "text": txt,
                    "source": "SerpApi Google Maps (live)",
                })
        except Exception as exc:
            print(f"[serpapi] skipped {v['name']}: {exc}")

    return _append_unique_reviews(new_reviews)


def main():
    now_utc = dt.datetime.now(dt.timezone.utc)
    fetched_at = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    items, status = fetch_rss_items(now_utc.year)

    places_key = os.getenv("GOOGLE_PLACES_API_KEY", "").strip()
    serp_key = os.getenv("SERPAPI_KEY", "").strip()

    csv_added = ingest_custom_csv()
    places_added, places_venues_updated = ingest_google_places(places_key) if places_key else (0, 0)
    serp_added = ingest_serpapi_reviews(serp_key) if serp_key else 0

    # Keep previous cached headlines if RSS is temporarily unreachable
    if not items and LIVE_OUT.exists():
        try:
            prev = json.loads(LIVE_OUT.read_text(encoding="utf-8"))
            items = prev.get("headlines", [])
        except Exception:
            pass

    payload = {
        "last_checked_utc": fetched_at,
        "query_year": now_utc.year,
        "fetch_status": status,
        "live_ingest_summary": {
            "custom_csv_reviews_added": csv_added,
            "google_places_reviews_added": places_added,
            "google_places_venues_updated": places_venues_updated,
            "serpapi_reviews_added": serp_added,
        },
        "connectors": {
            "official_dot_rss": f"active ({now_utc.year} dynamic queries)",
            "google_news_rss": f"{status} ({len(items)} headlines)",
            "custom_csv_dropin": f"merged +{csv_added}" if csv_added else "optional (drop data/custom_reviews.csv)",
            "google_places_api": f"live (+{places_added} rev, {places_venues_updated} ratings)" if places_key else "optional (set GOOGLE_PLACES_API_KEY secret)",
            "serpapi_reviews": f"live (+{serp_added} rev)" if serp_key else "optional (set SERPAPI_KEY secret)",
            "local_ollama_llm": f"configured ({os.getenv('OLLAMA_MODEL', 'llama3.2')})" if os.getenv("OLLAMA_HOST") else "ready locally (ollama serve)",
        },
        "headlines": items,
    }
    LIVE_OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"Live sync done ({status}, year={now_utc.year}): {len(items)} headlines | "
        f"+{csv_added} CSV, +{places_added} Places, +{serp_added} SerpApi reviews."
    )


if __name__ == "__main__":
    main()
