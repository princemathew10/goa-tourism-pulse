#!/usr/bin/env python3
"""
Hands-free monthly signal & verified review ingestion engine for Goa Tourism Pulse.

Active sources:
  1. Dynamic-year Google News RSS streams (always active, zero API keys needed).
  2. SerpApi Google Maps Reviews (activated via SERPAPI_KEY):
     - Enforces a strict credit & rate-limit budget (default 42 calls/run, safely
       under SerpApi Free's 50/hr rate limit and 250/mo quota).
     - Rotates balanced batches across all 4 categories & both tiers (never-fetched first).
     - Validates Goa GPS bounds and permanently caches serpapi_data_id / serpapi_place_id.
     - Paginates up to 2 pages per venue (Page 1 without `num`, Page 2 with `num=20`).
  3. Strictly verified Reddit traveler reports (r/goatravel & r/Goa):
     - Discovers recent threads via 4 targeted SerpApi Google Search calls (+ optional
       non-fatal PullPush enrichment).
     - Applies a 6-rule verification gate + sentiment inference before allowing any
       thread into the topic model; logs full audit counts into live_signals.json.
  4. Optional Google Places API (New) & local data/custom_reviews.csv drop-in.

Automatic Graduation:
  Once >= 150 real verified reviews accumulate in data/reviews_corpus.json, all
  synthetic "Structured Corpus" starter rows are automatically pruned so the topic
  model runs strictly on real verified guest feedback.
"""
import csv
import datetime as dt
import hashlib
import json
import os
import re
import time
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote_plus

import requests

ROOT = Path(__file__).resolve().parent.parent
LIVE_OUT = ROOT / "data" / "live_signals.json"
CORPUS_PATH = ROOT / "data" / "reviews_corpus.json"
VENUES_PATH = ROOT / "data" / "venues.json"
CUSTOM_CSV = ROOT / "data" / "custom_reviews.csv"

GOA_LAT_MIN, GOA_LAT_MAX = 14.80, 15.85
GOA_LNG_MIN, GOA_LNG_MAX = 73.60, 74.45
GRADUATION_THRESHOLD = 150

REDDIT_URL_RE = re.compile(
    r"^https?://(?:www\.|old\.)?reddit\.com/r/(goatravel|Goa)/comments/([a-z0-9]+)/",
    re.IGNORECASE,
)

REDDIT_SPAM_RE = re.compile(
    r"\b(?:selling|vip\s*pass(?:es)?|ga\s*pass(?:es)?|tickets?|hmu|dm\s*me|wanna\s*score|"
    r"travel\s*budd(?:y|ies)|anyone\s*around|need\s*pass(?:es)?|ootd|self[- ]?promo|"
    r"whatsapp|cab\s*available|bike\s*rental\s*available|plan\s*my|help\s*me\s*plan|"
    r"itinerary\s*check|suggest\s*me|looking\s*for\s*suggestions)\b|"
    r"looking\s*for\s+.*?\b(?:people|buddy|group|girl|company)\b|"
    r"\+91\s*\d",
    re.IGNORECASE,
)

EXPERIENCE_MARKERS = [
    "visited", "stayed", "went to", "spent", "my trip", "our trip", "just returned",
    "experience", "review", "ate at", "charged", "paid", "driver", "scam", "loved",
    "disappointed", "horrible", "amazing", "avoid", "worth", "days in goa",
    "nights in goa", "room", "shack", "water", "beach was", "hotel was", "food was",
]

GOA_ANCHORS = [
    "north goa", "south goa", "panjim", "panaji", "baga", "calangute", "anjuna",
    "vagator", "assagao", "siolim", "morjim", "arambol", "palolem", "agonda",
    "colva", "benaulim", "varca", "candolim", "dabolim", "mopa", "dudhsagar",
    "fontainhas", "canacona", "salcete", "bardez", "pernem", "ponda",
    "cabo de rama", "goa",
]

NEG_SENTIMENT_TERMS = [
    "scam", "scammed", "overpriced", "overcharged", "cartel", "mafia", "rude", "dirty",
    "filthy", "sewage", "stink", "smell", "polluted", "garbage", "litter", "trash",
    "worst", "horrible", "terrible", "awful", "disappointed", "disappointing", "avoid",
    "bad", "poor", "mould", "mold", "damp", "broken", "crowded", "overcrowded",
    "traffic", "gridlock", "loud", "noisy", "harass", "harassment", "touts", "cheat",
    "cheated", "fraud", "unsafe", "sick", "unwell", "pathetic", "waste of money",
    "refused", "stranded", "slow", "delay", "delayed", "waiting", "waited", "cockroach",
    "expensive", "rip off", "ripoff", "bitter", "ruined", "nightmare", "not worth",
]

POS_SENTIMENT_TERMS = [
    "amazing", "awesome", "loved", "beautiful", "spotless", "clean", "peaceful",
    "serene", "quiet", "best", "great", "wonderful", "fantastic", "superb", "excellent",
    "delicious", "tasty", "friendly", "warm", "helpful", "hidden gem", "recommend",
    "worth it", "magical", "stunning", "relaxing", "tranquil", "pristine", "gem",
    "incredible", "brilliant", "paradise", "comfortable", "memorable", "pleasant",
]

REDDIT_QUERIES = [
    'site:reddit.com/r/goatravel ("review" OR "experience" OR "stayed" OR "spent") (hotel OR resort OR beach OR restaurant)',
    'site:reddit.com/r/goatravel (taxi OR scam OR overpriced OR dirty OR sewage OR crowd OR traffic OR noise)',
    'site:reddit.com/r/goatravel ("loved" OR "recommend" OR "hidden gem" OR "amazing" OR "best") ("south goa" OR "north goa" OR beach OR cafe)',
    'site:reddit.com/r/Goa (tourist OR beach OR taxi OR restaurant OR hotel) ("experience" OR "review" OR "visited")',
]


class SerpApiBudget:
    """Enforces monthly/hourly call caps and stops cleanly on HTTP 429 / quota errors."""

    def __init__(self, max_calls: int | None = None, sleep_sec: float = 0.35):
        env_cap = int(os.getenv("SERPAPI_MAX_CALLS_PER_RUN", "42"))
        self.max_calls = max_calls if max_calls is not None else env_cap
        self.sleep_sec = sleep_sec
        self.used = 0
        self.exhausted = False
        self.last_error = None

    @property
    def remaining(self) -> int:
        if self.exhausted:
            return 0
        return max(0, self.max_calls - self.used)

    def can_spend(self, n: int = 1) -> bool:
        return not self.exhausted and (self.used + n <= self.max_calls)

    def get(self, params: dict, timeout: int = 20) -> dict | None:
        if not self.can_spend(1):
            return None
        if self.used > 0 and self.sleep_sec > 0:
            time.sleep(self.sleep_sec)
        self.used += 1
        try:
            resp = requests.get("https://serpapi.com/search.json", params=params, timeout=timeout)
        except Exception as exc:
            print(f"[serpapi] request error: {exc}")
            self.last_error = str(exc)
            return None

        if resp.status_code == 429:
            self.exhausted = True
            self.last_error = "HTTP 429 rate limit reached"
            print(f"[serpapi] {self.last_error}; halting further SerpApi calls.")
            return None
        if resp.status_code in (401, 403):
            self.exhausted = True
            self.last_error = f"HTTP {resp.status_code} auth/access error"
            print(f"[serpapi] {self.last_error}; halting further SerpApi calls.")
            return None
        if resp.status_code != 200:
            self.last_error = f"HTTP {resp.status_code}"
            print(f"[serpapi] non-200 status={resp.status_code} for engine={params.get('engine')}")
            return None

        try:
            data = resp.json()
        except Exception as exc:
            self.last_error = f"invalid JSON: {exc}"
            return None

        err = str(data.get("error") or "")
        if err:
            err_l = err.lower()
            self.last_error = err
            print(f"[serpapi] error ({params.get('engine')}): {err}")
            if any(k in err_l for k in ("run out of searches", "credit", "limit", "rate", "quota", "invalid api key")):
                self.exhausted = True
            return None
        return data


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


def _append_unique_reviews(new_reviews: list[dict], corpus_path: Path | None = None) -> tuple[int, bool, dict]:
    """
    Deduplicates and appends new reviews into reviews_corpus.json.
    Automatically graduates the corpus (prunes synthetic "Structured Corpus" starter
    rows) once >= GRADUATION_THRESHOLD real reviews are present.
    Returns (added_count, graduated_now, source_breakdown).
    """
    target = corpus_path or CORPUS_PATH
    if not target.exists():
        return 0, False, {}

    corpus = json.loads(target.read_text(encoding="utf-8"))
    existing = corpus.get("reviews", [])
    seen = {_review_hash(r.get("venue_name", ""), r.get("text", "")) for r in existing}

    added = 0
    for r in new_reviews:
        text = (r.get("text") or "").strip()
        if len(text) < 25:
            continue
        h = _review_hash(r.get("venue_name", ""), text)
        if h in seen:
            continue
        seen.add(h)
        existing.append(r)
        added += 1

    real_reviews = [r for r in existing if not str(r.get("source", "")).startswith("Structured Corpus")]
    has_synthetic = len(real_reviews) < len(existing)
    graduated_now = False

    if len(real_reviews) >= GRADUATION_THRESHOLD and has_synthetic:
        existing = real_reviews
        graduated_now = True
        corpus["provenance"] = "live_verified_google_maps_and_reddit"
        corpus["disclaimer"] = (
            "Live verified guest review corpus collected via SerpApi Google Maps Reviews and "
            "6-rule verified r/goatravel & r/Goa traveler reports. Deduplicated and expanded automatically every month."
        )
    elif len(real_reviews) >= GRADUATION_THRESHOLD:
        corpus["provenance"] = "live_verified_google_maps_and_reddit"

    # Re-assign clean contiguous IDs only when modified (or graduated)
    if added or graduated_now:
        for idx, r in enumerate(existing, 1):
            r["id"] = f"REV-{idx:04d}"
        corpus["reviews"] = existing
        corpus["total_reviews"] = len(existing)
        corpus["last_live_ingest_utc"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    breakdown = dict(Counter(r.get("source", "Unknown") for r in existing))
    corpus["source_breakdown"] = breakdown
    if added or graduated_now:
        target.write_text(json.dumps(corpus, indent=2, ensure_ascii=False), encoding="utf-8")
    return added, graduated_now, breakdown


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
                    "verified": True,
                })
    except Exception as exc:
        print(f"[custom_csv] skipped: {exc}")
        return 0
    added, _, _ = _append_unique_reviews(rows)
    return added


def ingest_google_places(api_key: str, max_venues: int = 12) -> tuple[int, int]:
    """Pulls live ratings, review counts & review text via Google Places API (New)."""
    if not api_key or not VENUES_PATH.exists():
        return 0, 0
    venues = json.loads(VENUES_PATH.read_text(encoding="utf-8"))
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
                    "verified": True,
                    "verification_score": 80,
                })
        except Exception as exc:
            print(f"[google_places] skipped {v['name']}: {exc}")

    if updated_venues:
        VENUES_PATH.write_text(json.dumps(venues, indent=2, ensure_ascii=False), encoding="utf-8")
    added, _, _ = _append_unique_reviews(new_reviews)
    return added, updated_venues


def _in_goa_bounds(lat, lng) -> bool:
    try:
        la, ln = float(lat), float(lng)
        return GOA_LAT_MIN <= la <= GOA_LAT_MAX and GOA_LNG_MIN <= ln <= GOA_LNG_MAX
    except (TypeError, ValueError):
        return False


def select_balanced_venue_batch(venues: list[dict], max_venues: int = 20) -> list[dict]:
    """
    Orders venues so never-fetched venues come first (oldest serpapi_last_fetched next).
    Within the never-fetched tier, interleaves round-robin across categories & tiers
    ordered by review_count descending so Run #1 covers Beaches, Restaurants, Hotels,
    and Heritage & Nature (Legacy + New Finds) evenly.
    """
    never = [v for v in venues if not v.get("serpapi_last_fetched")]
    fetched = sorted(
        [v for v in venues if v.get("serpapi_last_fetched")],
        key=lambda v: (v.get("serpapi_last_fetched", ""), -v.get("review_count", 0)),
    )

    cats = ["Beach", "Restaurant", "Hotel", "Heritage & Nature"]
    tiers = ["Legacy", "New Find"]
    buckets: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for v in never:
        key = (v.get("category", "Beach"), v.get("tier", "Legacy"))
        buckets[key].append(v)
    for key in buckets:
        buckets[key].sort(key=lambda x: -x.get("review_count", 0))

    ordered_never: list[dict] = []
    # Interleave Legacy then New Find within each category round-robin
    slot_order = [(c, "Legacy") for c in cats] + [(c, "New Find") for c in cats]
    # Add any unexpected category/tier pairs
    for k in sorted(buckets.keys()):
        if k not in slot_order:
            slot_order.append(k)

    while len(ordered_never) < max_venues:
        progressed = False
        for slot in slot_order:
            if buckets[slot]:
                ordered_never.append(buckets[slot].pop(0))
                progressed = True
                if len(ordered_never) >= max_venues:
                    break
        if not progressed:
            break

    combined = ordered_never + fetched
    return combined[:max_venues]


def _extract_serpapi_review_text(rev: dict) -> str:
    ext = rev.get("extracted_snippet") or {}
    if isinstance(ext, dict):
        if ext.get("translated"):
            return str(ext["translated"]).strip()
        if ext.get("original"):
            return str(ext["original"]).strip()
    return str(rev.get("snippet") or "").strip()


def _parse_iso_or_fallback(rev: dict, now_utc: dt.datetime) -> tuple[str, int]:
    for field in ("iso_date", "iso_date_of_last_edit"):
        raw = rev.get(field)
        if raw:
            m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", str(raw))
            if m:
                yr, mo, dy = m.group(1), m.group(2), m.group(3)
                mo_i = int(mo)
                if 1 <= mo_i <= 12:
                    return f"{yr}-{mo}-{dy}", mo_i
    return now_utc.strftime("%Y-%m-%d"), now_utc.month


def ingest_serpapi_reviews(
    api_key: str,
    budget: SerpApiBudget,
    venues_path: Path | None = None,
    corpus_path: Path | None = None,
    max_venues: int = 20,
    maps_call_reserve: int = 0,
) -> tuple[int, int, int]:
    """
    Fetches real Google Maps reviews via SerpApi with permanent data_id/place_id caching,
    Goa GPS validation, balanced category/tier rotation, and 2-page pagination.
    Returns (added_reviews, venues_updated, venues_attempted).
    """
    vpath = venues_path or VENUES_PATH
    if not api_key or not vpath.exists():
        return 0, 0, 0

    venues = json.loads(vpath.read_text(encoding="utf-8"))
    batch = select_balanced_venue_batch(venues, max_venues=max_venues)
    now_utc = dt.datetime.now(dt.timezone.utc)
    today_str = now_utc.strftime("%Y-%m-%d")
    new_reviews = []
    venues_updated = 0
    venues_attempted = 0
    dirty_venues = False

    def _can_call(n: int = 1) -> bool:
        return (budget.remaining - maps_call_reserve) >= n and not budget.exhausted

    for v in batch:
        if not _can_call(1):
            break

        data_id = v.get("serpapi_data_id")
        place_id = v.get("serpapi_place_id")

        # Step 1: Resolve & cache Google Maps data_id / place_id (only once per venue)
        if not data_id and not place_id:
            if not _can_call(2):
                # Avoid burning final call resolving ID with no call left for reviews
                break
            gdata = budget.get({
                "engine": "google_maps",
                "q": f"{v['name']}, {v['taluka']}, Goa, India",
                "type": "search",
                "hl": "en",
                "gl": "in",
                "ll": f"@{v['lat']},{v['lng']},14z",
                "api_key": api_key,
            })
            if not gdata:
                if budget.exhausted:
                    break
                v["serpapi_last_fetched"] = today_str
                dirty_venues = True
                continue

            match = gdata.get("place_results")
            if not isinstance(match, dict):
                lres = gdata.get("local_results") or []
                match = lres[0] if lres else None

            if not match:
                print(f"[serpapi-maps] no match for {v['name']}")
                v["serpapi_last_fetched"] = today_str
                dirty_venues = True
                continue

            gps = match.get("gps_coordinates") or {}
            if gps and ("latitude" in gps and "longitude" in gps):
                if not _in_goa_bounds(gps.get("latitude"), gps.get("longitude")):
                    print(f"[serpapi-maps] rejected out-of-Goa match for {v['name']}: {gps}")
                    v["serpapi_last_fetched"] = today_str
                    dirty_venues = True
                    continue

            data_id = match.get("data_id")
            place_id = match.get("place_id")
            if data_id:
                v["serpapi_data_id"] = data_id
                dirty_venues = True
            if place_id:
                v["serpapi_place_id"] = place_id
                dirty_venues = True
            if match.get("rating"):
                v["rating"] = round(float(match["rating"]), 1)
                dirty_venues = True
            if match.get("reviews"):
                v["review_count"] = int(match["reviews"])
                dirty_venues = True

            if not data_id and not place_id:
                v["serpapi_last_fetched"] = today_str
                dirty_venues = True
                continue

        # Step 2: Fetch Page 1 (NEVER pass `num` on page 1 without next_page_token!)
        if not _can_call(1):
            break

        venues_attempted += 1
        p1_params = {
            "engine": "google_maps_reviews",
            "sort_by": "newestFirst",
            "hl": "en",
            "api_key": api_key,
        }
        if data_id:
            p1_params["data_id"] = data_id
        else:
            p1_params["place_id"] = place_id

        r1 = budget.get(p1_params)
        if not r1:
            if budget.exhausted:
                break
            v["serpapi_last_fetched"] = today_str
            dirty_venues = True
            continue

        # Refresh live rating & total review count from place_info on page 1
        pinfo = r1.get("place_info") or {}
        if pinfo.get("rating"):
            v["rating"] = round(float(pinfo["rating"]), 1)
            venues_updated += 1
            dirty_venues = True
        if pinfo.get("reviews"):
            v["review_count"] = int(pinfo["reviews"])
            dirty_venues = True

        collected_raw = list(r1.get("reviews") or [])

        # Step 3: Fetch Page 2 if next_page_token exists and budget allows (pass `num=20`)
        next_token = (r1.get("serpapi_pagination") or {}).get("next_page_token")
        if next_token and _can_call(1):
            p2_params = {
                "engine": "google_maps_reviews",
                "sort_by": "newestFirst",
                "hl": "en",
                "next_page_token": next_token,
                "num": 20,
                "api_key": api_key,
            }
            if data_id:
                p2_params["data_id"] = data_id
            else:
                p2_params["place_id"] = place_id
            r2 = budget.get(p2_params)
            if r2:
                collected_raw.extend(r2.get("reviews") or [])

        kept_for_venue = 0
        for rev in collected_raw:
            txt = _extract_serpapi_review_text(rev)
            alpha_words = re.findall(r"[A-Za-z]{2,}", txt)
            if len(txt) < 25 or len(alpha_words) < 5:
                continue
            try:
                rt = float(rev.get("rating", 0) or 0)
            except (TypeError, ValueError):
                continue
            if rt <= 0:
                continue
            rt = max(1.0, min(5.0, rt))
            date_str, month = _parse_iso_or_fallback(rev, now_utc)
            user = rev.get("user") or {}
            is_local_guide = bool(user.get("local_guide"))
            user_rev_cnt = int(user.get("reviews") or 0) if str(user.get("reviews") or "").isdigit() else 0
            likes = int(rev.get("likes") or 0) if str(rev.get("likes") or "").isdigit() else 0

            v_score = 75
            if is_local_guide:
                v_score += 15
            if user_rev_cnt >= 10 or likes >= 1:
                v_score += 10

            new_reviews.append({
                "date": date_str,
                "month": month,
                "venue_id": v["id"],
                "venue_name": v["name"],
                "category": v["category"],
                "tier": v["tier"],
                "region": v["region"],
                "taluka": v["taluka"],
                "traveler_type": "Google Local Guide" if is_local_guide else "Google Maps Guest",
                "rating": round(rt, 1),
                "sentiment_score": round((rt - 3.0) / 2.0, 2),
                "text": txt,
                "source": "SerpApi Google Maps (live)",
                "verified": True,
                "verification_score": min(100, v_score),
                "review_url": str(rev.get("link") or ""),
            })
            kept_for_venue += 1

        v["serpapi_last_fetched"] = today_str
        dirty_venues = True
        print(f"[serpapi-maps] {v['name']}: fetched {len(collected_raw)} raw, kept {kept_for_venue} substantive reviews")

    if dirty_venues:
        vpath.write_text(json.dumps(venues, indent=2, ensure_ascii=False), encoding="utf-8")

    added, graduated, _ = _append_unique_reviews(new_reviews, corpus_path=corpus_path)
    if graduated:
        print(f"[corpus] GRADUATED to 100% live verified corpus (threshold={GRADUATION_THRESHOLD}).")
    return added, venues_updated, venues_attempted


def infer_reddit_rating(text: str) -> tuple[float | None, float]:
    """
    Infers a conservative pseudo-rating and sentiment score from Reddit review text.
    Returns (None, 0.0) when sentiment is ambiguous/neutral so noise is rejected.
    """
    tl = text.lower()
    neg_hits = sum(1 for kw in NEG_SENTIMENT_TERMS if kw in tl)
    pos_hits = sum(1 for kw in POS_SENTIMENT_TERMS if kw in tl)

    if neg_hits == 0 and pos_hits == 0:
        return None, 0.0
    if neg_hits >= 2 and neg_hits > pos_hits:
        rating = 1.5 if neg_hits >= 4 else 2.0
        return rating, round(-min(0.95, 0.45 + 0.1 * neg_hits), 2)
    if neg_hits >= 1 and neg_hits >= pos_hits:
        if neg_hits == pos_hits and neg_hits < 2:
            # Ambiguous single-hit tie
            return None, 0.0
        return 3.0, round(-0.20 if neg_hits > pos_hits else -0.05, 2)
    if pos_hits >= 2 and pos_hits > neg_hits:
        rating = 5.0 if pos_hits >= 4 and neg_hits == 0 else 4.5
        return rating, round(min(0.95, 0.45 + 0.1 * pos_hits), 2)
    return None, 0.0


def _match_goa_venue(text_lower: str, venues: list[dict]) -> tuple[dict | None, str | None]:
    # Prefer longest exact venue-name match (ignoring parenthetical qualifiers)
    best_venue = None
    best_len = 0
    for v in venues:
        base_name = re.sub(r"\s*\([^)]*\)", "", v["name"]).strip().lower()
        if len(base_name) >= 5 and re.search(rf"\b{re.escape(base_name)}\b", text_lower):
            if len(base_name) > best_len:
                best_venue = v
                best_len = len(base_name)
    if best_venue:
        return best_venue, best_venue["name"]

    for anchor in GOA_ANCHORS:
        if re.search(rf"\b{re.escape(anchor)}\b", text_lower):
            return None, anchor.title()
    return None, None


def _parse_age_months(raw_date: str | None, now_utc: dt.datetime) -> tuple[float | None, str, int]:
    """Parses Google/Reddit date strings (relative or ISO/Month-DD-YYYY) into age in months."""
    fallback_date = now_utc.strftime("%Y-%m-%d")
    if not raw_date:
        return None, fallback_date, now_utc.month
    s = str(raw_date).strip()

    # ISO timestamp or date
    m_iso = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m_iso:
        parsed = dt.datetime(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)), tzinfo=dt.timezone.utc)
        age_m = max(0.0, (now_utc - parsed).days / 30.44)
        return age_m, parsed.strftime("%Y-%m-%d"), parsed.month

    sl = s.lower()
    m_rel = re.search(r"(\d+)\s+(hour|day|week|month|year)s?\s+ago", sl)
    if m_rel:
        val = int(m_rel.group(1))
        unit = m_rel.group(2)
        days = {"hour": val / 24, "day": val, "week": val * 7, "month": val * 30.44, "year": val * 365.25}[unit]
        approx = now_utc - dt.timedelta(days=days)
        return days / 30.44, approx.strftime("%Y-%m-%d"), approx.month

    for fmt in ("%b %d, %Y", "%d %b %Y", "%B %d, %Y"):
        try:
            parsed = dt.datetime.strptime(s, fmt).replace(tzinfo=dt.timezone.utc)
            age_m = max(0.0, (now_utc - parsed).days / 30.44)
            return age_m, parsed.strftime("%Y-%m-%d"), parsed.month
        except ValueError:
            continue

    return None, fallback_date, now_utc.month


def _infer_category_from_text(tl: str) -> str:
    if any(k in tl for k in ("hotel", "resort", "room", "stay", "homestay", "villa", "hostel")):
        return "Hotel"
    if any(k in tl for k in ("restaurant", "cafe", "bakery", "bar", "food", "thali", "dinner", "brunch", "cocktail")):
        return "Restaurant"
    if any(k in tl for k in ("fort", "church", "temple", "waterfall", "dudhsagar", "fontainhas", "sanctuary", "spice")):
        return "Heritage & Nature"
    return "Beach"


def verify_reddit_post(post: dict, venues: list[dict], now_utc: dt.datetime | None = None) -> tuple[bool, dict]:
    """
    6-Rule Verification Gate for r/goatravel and r/Goa Reddit posts.
    Returns (True, review_dict) if verified (all hard gates pass AND score >= 60),
    or (False, {"reason": str, "score": int}).
    """
    now = now_utc or dt.datetime.now(dt.timezone.utc)
    url = str(post.get("url") or "").strip()
    title = str(post.get("title") or "").strip()
    body = str(post.get("body") or "").strip()
    combined = f"{title}. {body}".strip() if body else title
    combined_l = combined.lower()
    title_l = title.lower()

    # Rule 1: Subreddit & Thread URL Gate (Hard)
    m_url = REDDIT_URL_RE.match(url)
    if not m_url:
        return False, {"reason": "invalid_subreddit_or_url", "score": 0}
    subreddit = m_url.group(1)

    author = str(post.get("author") or "").strip()
    if author.lower() in ("[deleted]", "automoderator"):
        return False, {"reason": "deleted_or_bot_author", "score": 0}
    if post.get("removed_by_category"):
        return False, {"reason": "removed_post", "score": 0}

    # Rule 2: Spam / Ticket Resale / Non-Review Noise Gate (Hard Block)
    if REDDIT_SPAM_RE.search(title) or REDDIT_SPAM_RE.search(body[:300]):
        return False, {"reason": "spam_or_solicitation", "score": 0}

    has_exp = any(marker in combined_l for marker in EXPERIENCE_MARKERS)
    if title.strip().endswith("?") and not has_exp:
        return False, {"reason": "question_not_review", "score": 0}

    # Rule 3: First-Hand Experiential Marker Gate (Hard, +30 pts)
    if not has_exp:
        return False, {"reason": "no_experience_marker", "score": 0}
    score = 30
    signals = ["first_hand_experience"]

    # Rule 4: Substantive Content Quality Gate (Hard, +20 pts)
    words = re.findall(r"[A-Za-z0-9']+", combined)
    alpha_chars = [c for c in combined if c.isalpha()]
    upper_ratio = (sum(1 for c in alpha_chars if c.isupper()) / len(alpha_chars)) if alpha_chars else 0.0
    url_count = len(re.findall(r"https?://", combined))
    if len(combined) < 60 or len(words) < 12 or upper_ratio >= 0.55 or url_count >= 3:
        return False, {"reason": "low_content_quality", "score": score}
    score += 20
    signals.append("substantive_text")

    # Rule 5: Goa Place / Venue Grounding (+25 pts, mandatory >= 1 entity match)
    matched_venue, matched_anchor = _match_goa_venue(combined_l, venues)
    if not matched_anchor:
        return False, {"reason": "no_goa_location_match", "score": score}
    score += 25
    signals.append(f"place:{matched_anchor}")

    # Rule 6: Community Corroboration & Recency (+25 pts)
    num_comments = int(post.get("num_comments") or 0)
    upvotes = int(post.get("score") or 0)
    if num_comments >= 3 or upvotes >= 5:
        score += 15
        signals.append(f"corroborated(c={num_comments},s={upvotes})")

    age_months, date_str, month = _parse_age_months(post.get("date"), now)
    if age_months is not None and age_months > 24.0:
        return False, {"reason": "stale_over_24mo", "score": score}
    if age_months is not None and age_months <= 18.0:
        score += 10
        signals.append("recent_<=18mo")
    elif age_months is None:
        # SerpApi qdr:y already bounds recency when no snippet date string is rendered
        if post.get("from_qdr_y"):
            score += 10
            signals.append("recent_qdr_y")

    if score < 60:
        return False, {"reason": f"score_below_threshold({score})", "score": score}

    # Sentiment & Pseudo-Rating Gate (reject ambiguous/neutral posts)
    rating, sentiment_score = infer_reddit_rating(combined)
    if rating is None:
        return False, {"reason": "ambiguous_sentiment", "score": score}

    region = matched_venue["region"] if matched_venue else ("South Goa" if "south goa" in combined_l else "North Goa")
    taluka = matched_venue["taluka"] if matched_venue else ("Canacona" if "south goa" in combined_l else "Goa")
    category = matched_venue["category"] if matched_venue else _infer_category_from_text(combined_l)
    tier = matched_venue["tier"] if matched_venue else "Legacy"

    return True, {
        "date": date_str,
        "month": month,
        "venue_id": matched_venue["id"] if matched_venue else "goa-community-report",
        "venue_name": matched_venue["name"] if matched_venue else "Goa Community Report",
        "category": category,
        "tier": tier,
        "region": region,
        "taluka": taluka,
        "traveler_type": f"Verified Reddit (r/{subreddit})",
        "rating": rating,
        "sentiment_score": sentiment_score,
        "text": combined[:480],
        "source": f"Verified Reddit (r/{subreddit})",
        "verified": True,
        "verification_score": min(100, score),
        "review_url": url,
        "_audit": {
            "title": title,
            "url": url,
            "subreddit": subreddit,
            "verification_score": min(100, score),
            "inferred_rating": rating,
            "matched_venue": matched_venue["name"] if matched_venue else matched_anchor,
            "signals": signals,
        },
    }


def _extract_counts_from_snippet(res: dict) -> tuple[int, int]:
    """Extracts approximate Reddit comment/upvote counts from SerpApi Google result metadata."""
    comments = 0
    upvotes = 0
    rich = json.dumps(res.get("rich_snippet") or {}) + " " + " ".join(str(x) for x in (res.get("extensions") or []))
    mc = re.search(r"(\d+)\+?\s*comments?", rich, re.IGNORECASE)
    mu = re.search(r"(\d+)\+?\s*(?:upvotes?|votes?|likes?)", rich, re.IGNORECASE)
    if mc:
        comments = int(mc.group(1))
    if mu:
        upvotes = int(mu.group(1))
    return comments, upvotes


def _fetch_pullpush_candidates() -> list[dict]:
    """Best-effort PullPush enrichment (0 SerpApi credits, 8s timeout, non-fatal)."""
    try:
        resp = requests.get(
            "https://api.pullpush.io/reddit/search/submission/",
            params={"subreddit": "goatravel", "size": 10, "sort": "desc", "sort_type": "created_utc"},
            headers={"User-Agent": "GoaTourismPulse/1.0"},
            timeout=8,
        )
        if resp.status_code != 200:
            return []
        out = []
        for p in (resp.json().get("data") or []):
            permalink = p.get("permalink") or ""
            url = f"https://www.reddit.com{permalink}" if permalink.startswith("/") else str(p.get("url") or "")
            created = p.get("created_utc")
            date_iso = (
                dt.datetime.fromtimestamp(created, dt.timezone.utc).strftime("%Y-%m-%d")
                if created else None
            )
            out.append({
                "url": url,
                "title": p.get("title") or "",
                "body": p.get("selftext") or "",
                "author": p.get("author") or "",
                "removed_by_category": p.get("removed_by_category"),
                "num_comments": int(p.get("num_comments") or 0),
                "score": int(p.get("score") or 0),
                "date": date_iso,
                "from_qdr_y": False,
            })
        return out
    except Exception as exc:
        print(f"[reddit-pullpush] skipped (non-fatal): {exc}")
        return []


def ingest_verified_reddit_reviews(
    api_key: str,
    budget: SerpApiBudget,
    venues: list[dict],
    corpus_path: Path | None = None,
) -> tuple[int, dict]:
    """
    Runs 4 targeted SerpApi Google searches (+ optional PullPush enrichment) for
    r/goatravel and r/Goa threads, filters every candidate through the 6-rule
    verification gate, appends verified reports, and returns (added_count, audit_dict).
    """
    candidates: list[dict] = []
    seen_urls: set[str] = set()

    def _add_candidate(c: dict):
        u = str(c.get("url") or "").split("?")[0].rstrip("/")
        if not u or u in seen_urls:
            return
        seen_urls.add(u)
        c["url"] = u + "/"
        candidates.append(c)

    # Primary: 4 targeted SerpApi engine=google queries (reliable from GitHub Actions)
    if api_key and not budget.exhausted:
        for q in REDDIT_QUERIES:
            if not budget.can_spend(1):
                break
            gdata = budget.get({
                "engine": "google",
                "q": q,
                "gl": "in",
                "hl": "en",
                "num": 10,
                "tbs": "qdr:y",
                "api_key": api_key,
            })
            if not gdata:
                continue
            for res in (gdata.get("organic_results") or []):
                comments, upvotes = _extract_counts_from_snippet(res)
                _add_candidate({
                    "url": res.get("link") or "",
                    "title": res.get("title") or "",
                    "body": res.get("snippet") or "",
                    "author": "",
                    "num_comments": comments,
                    "score": upvotes,
                    "date": res.get("date"),
                    "from_qdr_y": True,
                })
            for df in (gdata.get("discussions_and_forums") or []):
                comments, upvotes = _extract_counts_from_snippet(df)
                ext_text = " ".join(
                    str(a.get("snippet") or "")
                    for a in (df.get("extensions") or []) if isinstance(a, dict)
                )
                _add_candidate({
                    "url": df.get("link") or "",
                    "title": df.get("title") or "",
                    "body": df.get("snippet") or ext_text,
                    "author": "",
                    "num_comments": comments or int(re.sub(r"\D", "", str(df.get("comments") or "0")) or 0),
                    "score": upvotes,
                    "date": df.get("date"),
                    "from_qdr_y": True,
                })

    # Secondary: best-effort PullPush enrichment (0 SerpApi credits, 8s timeout)
    for pp in _fetch_pullpush_candidates():
        _add_candidate(pp)

    accepted_reviews: list[dict] = []
    verified_samples: list[dict] = []
    rejection_reasons: Counter = Counter()
    now_utc = dt.datetime.now(dt.timezone.utc)

    for c in candidates:
        ok, res = verify_reddit_post(c, venues, now_utc=now_utc)
        if ok:
            audit_entry = res.pop("_audit")
            accepted_reviews.append(res)
            verified_samples.append(audit_entry)
        else:
            rejection_reasons[res["reason"]] += 1

    verified_samples.sort(key=lambda x: -x["verification_score"])
    added, _, _ = _append_unique_reviews(accepted_reviews, corpus_path=corpus_path)

    audit = {
        "candidates_scanned": len(candidates),
        "verified_accepted": len(accepted_reviews),
        "newly_added_to_corpus": added,
        "rejected_count": len(candidates) - len(accepted_reviews),
        "rejection_reasons": dict(rejection_reasons.most_common()),
        "verified_samples": verified_samples[:8],
    }
    print(
        f"[reddit-gate] scanned={audit['candidates_scanned']} verified={audit['verified_accepted']} "
        f"added={added} rejected={audit['rejected_count']} reasons={audit['rejection_reasons']}"
    )
    return added, audit


def main():
    now_utc = dt.datetime.now(dt.timezone.utc)
    fetched_at = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    items, status = fetch_rss_items(now_utc.year)

    places_key = os.getenv("GOOGLE_PLACES_API_KEY", "").strip()
    serp_key = os.getenv("SERPAPI_KEY", "").strip()
    venues = json.loads(VENUES_PATH.read_text(encoding="utf-8")) if VENUES_PATH.exists() else []

    csv_added = ingest_custom_csv()
    places_added, places_venues_updated = ingest_google_places(places_key) if places_key else (0, 0)

    budget = SerpApiBudget()
    serp_maps_added, serp_venues_updated, serp_venues_attempted = 0, 0, 0
    reddit_added = 0
    reddit_audit = {
        "candidates_scanned": 0,
        "verified_accepted": 0,
        "newly_added_to_corpus": 0,
        "rejected_count": 0,
        "rejection_reasons": {},
        "verified_samples": [],
    }

    if serp_key:
        # Reserve 4 SerpApi calls for the verified Reddit Google Search collector
        serp_maps_added, serp_venues_updated, serp_venues_attempted = ingest_serpapi_reviews(
            serp_key, budget, max_venues=20, maps_call_reserve=4
        )
        # Reload updated venues (with cached IDs & ratings) for Reddit venue grounding
        venues = json.loads(VENUES_PATH.read_text(encoding="utf-8")) if VENUES_PATH.exists() else []
        reddit_added, reddit_audit = ingest_verified_reddit_reviews(serp_key, budget, venues)

    # Read final corpus source breakdown for connector display
    corpus_meta = {}
    if CORPUS_PATH.exists():
        c_data = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
        corpus_meta = {
            "total_reviews": c_data.get("total_reviews", len(c_data.get("reviews", []))),
            "provenance": c_data.get("provenance", "unknown"),
            "source_breakdown": c_data.get("source_breakdown")
            or dict(Counter(r.get("source", "Unknown") for r in c_data.get("reviews", []))),
        }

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
            "serpapi_maps_reviews_added": serp_maps_added,
            "serpapi_venues_updated": serp_venues_updated,
            "serpapi_venues_attempted": serp_venues_attempted,
            "reddit_verified_reviews_added": reddit_added,
            "serpapi_calls_used_this_run": budget.used,
            "serpapi_call_budget": budget.max_calls,
            "serpapi_last_error": budget.last_error,
            "corpus_total_reviews": corpus_meta.get("total_reviews", 0),
            "corpus_provenance": corpus_meta.get("provenance", "unknown"),
        },
        "reddit_verification_audit": reddit_audit,
        "connectors": {
            "google_maps_serpapi": (
                f"live (+{serp_maps_added} rev, {serp_venues_updated} ratings)"
                if serp_key else "optional (set SERPAPI_KEY secret)"
            ),
            "reddit_verified_gate": (
                f"live ({reddit_audit['verified_accepted']}/{reddit_audit['candidates_scanned']} verified, +{reddit_added})"
                if serp_key else "optional (uses SERPAPI_KEY)"
            ),
            "serpapi_calls_used_this_run": (
                f"{budget.used} / {budget.max_calls} calls"
                + (" (capped)" if budget.exhausted else "")
                if serp_key else "0 / 42 (no key)"
            ),
            "google_news_rss": f"{status} ({len(items)} headlines)",
            "google_places_api": (
                f"live (+{places_added} rev, {places_venues_updated} ratings)"
                if places_key else "optional (set GOOGLE_PLACES_API_KEY)"
            ),
            "local_ollama_llm": (
                f"configured ({os.getenv('OLLAMA_MODEL', 'llama3.2')})"
                if os.getenv("OLLAMA_HOST") else "ready locally (ollama serve)"
            ),
        },
        "headlines": items,
    }
    LIVE_OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"Live sync done ({status}, year={now_utc.year}): {len(items)} headlines | "
        f"+{csv_added} CSV, +{places_added} Places, +{serp_maps_added} SerpApi Maps "
        f"({serp_venues_attempted} venues), +{reddit_added} Verified Reddit | "
        f"SerpApi calls={budget.used}/{budget.max_calls} | corpus={corpus_meta.get('total_reviews', 0)} "
        f"({corpus_meta.get('provenance', 'unknown')})"
    )


if __name__ == "__main__":
    main()
