#!/usr/bin/env python3
"""
Builds a structured, multi-category, 12-month Goa guest review corpus
(data/reviews_corpus.json) anchored to real venues and verified 2025-2026
public themes (taxi pricing, GSPCB water quality alerts, peak tariff surges,
hotel maintenance/mould, crowding, wait times, Blue Flag beaches, new Siolim/
Assagao dining, hinterland homestays, and spiritual circuits).

Provenance is explicitly tagged inside every dataset output so downstream
users can swap or append real Google Places / TripAdvisor / OTA exports.
"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENUES_PATH = ROOT / "data" / "venues.json"
OUT_PATH = ROOT / "data" / "reviews_corpus.json"

rng = random.Random(202612)

NEGATIVE_TEMPLATES = {
    "taxi_transport": {
        "categories": ["Beach", "Hotel", "Restaurant", "Heritage & Nature"],
        "months_weight": [1.3, 1.2, 1.0, 0.9, 1.0, 0.8, 0.8, 0.8, 0.9, 1.1, 1.4, 1.6],
        "texts": [
            "Airport taxi driver refused two separate drops and demanded 700 extra rupees; ride-hailing apps simply showed no cabs available and we waited 45 minutes.",
            "Taxi cartel pricing is unbearable. Charged ₹1800 for a 12 km ride from the beach back to our hotel with zero meter and hostile attitude toward Uber or Ola.",
            "Paid more for local cabs in three days than our return flight. Transport mafia refuses app cabs near the resort gate, ruining the holiday value.",
            "Shuttle and taxi fares quoted at ₹2500 for short hops between villages. Rental scooters were scarce and no transparent rate card existed.",
            "Even booking through the hotel desk took 40 minutes because outside app taxis are blocked by local unions near the beach road."
        ],
        "ratings": [1, 2, 2, 1, 2, 3],
        "label": "Taxi Fares & App-Cab Restrictions"
    },
    "water_sanitation": {
        "categories": ["Beach"],
        "months_weight": [1.0, 0.9, 0.9, 1.0, 1.1, 1.5, 1.6, 1.5, 1.4, 1.2, 1.1, 1.2],
        "texts": [
            "Went for a morning swim and immediately smelled sewage discharge near the shoreline. Litter and plastic bottles piled up behind the shacks.",
            "Beach water looked murky with a strong drain odor after rain. Saw GSPCB fecal bacteria warning posts online and decided not to let kids swim.",
            "Noticeable sewage runoff cutting across the sand near the parking approach. Restrooms at the beach entrance had broken taps and poor hygiene.",
            "Plastic waste, glass shards, and stale food garbage gathered along the high-tide line by evening despite supposed beach-cleaning contracts.",
            "Swam here on day one and felt unwell the next morning; locals mentioned stormwater drains mixing with wastewater near the estuary."
        ],
        "ratings": [1, 2, 1, 2, 2],
        "label": "Beach Water Quality & Sewage"
    },
    "hotel_tariff_maintenance": {
        "categories": ["Hotel"],
        "months_weight": [1.4, 1.2, 0.9, 0.9, 1.1, 1.3, 1.3, 1.2, 1.0, 1.1, 1.4, 1.7],
        "texts": [
            "Room cost ₹5000+ a night yet had damp mould patches on the bathroom wall, musty curtains, and flickering AC. Overpriced compared to Vietnam or Sri Lanka.",
            "Peak-season tariff jumped three times for dated rooms with peeling paint and slow hot water. Management blamed holiday demand instead of upkeep.",
            "Check-in took nearly an hour during the afternoon bank, bathroom fittings leaked, and housekeeping missed replenishing towels twice.",
            "Charged luxury rates above ₹40000 for festive week while older wing suites badly need renovation, soundproofing, and better humidity control.",
            "Stale damp smell inside the room during humid weather, broken wardrobe hinge, and hidden mandatory gala dinner fees at checkout."
        ],
        "ratings": [1, 2, 2, 3, 2, 3],
        "label": "Tariff Surge, Mould & Room Upkeep"
    },
    "crowding_parking": {
        "categories": ["Beach", "Heritage & Nature", "Restaurant"],
        "months_weight": [1.5, 1.3, 1.0, 0.8, 1.1, 0.7, 0.9, 1.0, 0.8, 1.0, 1.4, 1.8],
        "texts": [
            "Unbearable bumper-to-bumper traffic jam for 40 minutes on narrow village lanes. Zero structured parking and aggressive touts waving cars into paid dust lots.",
            "Overcrowded shoreline with loud groups leaving trash behind and zero quiet space left. Feels far too chaotic compared to five years ago.",
            "Jeep syndicate counter at the sanctuary entrance forced long chaotic waits under the sun with poor queue signage and cash-only pricing.",
            "Narrow lane gridlock caused by Instagram photo crowds stopping scooters mid-road. Needs pedestrian-only slots and proper shuttle parking.",
            "Weekend coach overflow blocked the heritage entrance; scarce shaded seating and dirty public toilets detracted from the visit."
        ],
        "ratings": [2, 3, 2, 2, 3],
        "label": "Overcrowding, Traffic & Parking"
    },
    "service_pricing_value": {
        "categories": ["Restaurant", "Hotel", "Beach"],
        "months_weight": [1.3, 1.2, 1.0, 0.9, 0.9, 0.8, 0.8, 0.8, 0.9, 1.1, 1.3, 1.6],
        "texts": [
            "Waited 45 minutes for a table even after calling ahead, then another 35 minutes for cold seafood starters. Prices felt closer to Mumbai five-stars.",
            "Steep cover charges, market-rate seafood billed without upfront prices, and service slowed drastically once the sunset crowd arrived.",
            "Shack staff pushed pricey platters and resisted sharing WiFi or clean menu cards. Overall holiday cost now rivals Thailand without matching service.",
            "Disappointing value for money: tiny cocktail pours at ₹950 plus heavy service charge and indifferent waiting staff during busy weekend hours.",
            "Long queue out the door with tight uncomfortable seating, rushed billing, and slow kitchen turnaround during live-band nights."
        ],
        "ratings": [2, 2, 3, 2, 3],
        "label": "Service Delays & Value Erosion"
    },
    "noise_touts": {
        "categories": ["Beach", "Restaurant", "Hotel"],
        "months_weight": [1.4, 1.3, 1.0, 0.7, 0.7, 0.4, 0.4, 0.4, 0.6, 1.0, 1.4, 1.7],
        "texts": [
            "Heavy bass music pounded past 1 AM from nearby cliff clubs shaking our cottage windows. Impossible for families or light sleepers to rest.",
            "Persistent hawkers and massage touts approached every ten minutes on the sand, interrupting sunset and pressuring solo travellers.",
            "Aggressive water-sports brokers crowded the beachfront shouting inflated package rates with little visible safety briefing.",
            "Deafening nightclub audio bled right across the quiet cove; enforcement of the 10 PM sound limit seems nonexistent on weekends."
        ],
        "ratings": [2, 2, 3, 1, 2],
        "label": "Late-Night Noise & Beach Touts"
    }
}

POSITIVE_TEMPLATES = {
    "culinary_craft": {
        "categories": ["Restaurant"],
        "texts": [
            "Extraordinary craft cocktails and warm hospitality in a restored Indo-Portuguese courtyard. Easily rivals top bars in Singapore and Mumbai.",
            "Sublime Goan seafood thali and crisp rava-fried kingfish at honest prices. Consistent quality across decades and worth every minute of the wait.",
            "Brilliant live-fire plates, thoughtful regional storytelling, and deeply knowledgeable bartenders showcasing local feni and seasonal produce.",
            "Slow-lunch magic under mango trees in a century-old Goan house. Inventive menu, gracious pacing, and impeccable wine pairing."
        ]
    },
    "blue_flag_serenity": {
        "categories": ["Beach"],
        "texts": [
            "Crystal-clear Blue Flag waters, spotless golden sand, and zero aggressive hawkers. Felt peaceful, safe, and rejuvenating at sunrise.",
            "Quiet palm-fringed crescent cove perfect for kayaking and morning swims. Respectful eco-huts and clean lifeguard-monitored shoreline.",
            "Protected turtle sanctuary beach with breathtaking sunset skies and genuinely unhurried coastal energy."
        ]
    },
    "luxury_hospitality": {
        "categories": ["Hotel"],
        "texts": [
            "Flawless warm service from security gate to front desk. Lush landscaped gardens, spotless rooms, and attentive staff who remembered our names.",
            "Superb family resort with effortless beach access, sparkling pool maintenance, and delicious coastal breakfast spread.",
            "Refreshing design-forward stay bringing true institutional Taj hospitality to South Goa with serene balconies and quiet evenings."
        ]
    },
    "heritage_hinterland": {
        "categories": ["Heritage & Nature"],
        "texts": [
            "Stunning pastel Indo-Portuguese architecture, artisan bakeries, and engaging heritage walk guides. Magical even during monsoon drizzle.",
            "Lush emerald Western Ghats scenery, misty trails, and warm village homestays that showcase Goa far beyond its beaches.",
            "Deeply moving spiritual atmosphere and thoughtfully landscaped grounds celebrating Goan riverine and cultural traditions."
        ]
    }
}


def compose_negative_review(topic_key, venue, rng):
    vname = venue["name"]
    area = venue["taluka"]
    if topic_key == "taxi_transport":
        openers = [
            f"Transport near {vname} was a nightmare.",
            f"Getting around {area} ruined part of our stay.",
            f"Local taxi cartel pricing around {vname} felt completely unfair.",
            f"Airport pickup to {area} was shockingly expensive.",
        ]
        middles = [
            "The driver demanded ₹700 extra for a second hotel drop and left us stranded.",
            "Quoted ₹1800 for a short 12 km ride with zero meter or fixed fare card.",
            "Local unions blocked Uber and Ola app cabs from entering the main road.",
            "Shuttle fares cost ₹2400 between nearby villages and rental scooters ran out.",
        ]
        closers = [
            "App cab restrictions hurt Goa more than flights.",
            "We waited 45 minutes just to arrange an alternate cab.",
            "Without transparent meter rates, local travel costs exceed airfare.",
        ]
    elif topic_key == "water_sanitation":
        openers = [
            f"Disappointed by coastal water quality at {vname}.",
            f"Sanitation and cleanliness near {area} shoreline fell sharply.",
            f"Swimming safety at {vname} felt questionable this week.",
            f"Waste management around the {vname} approach road needs urgent help.",
        ]
        middles = [
            "There was a noticeable sewage drain odor mixing with the sea water after rain.",
            "Plastic bottles, glass litter, and garbage piled up behind the beach shacks.",
            "Murky runoff water reminded us of the GSPCB fecal bacteria advisories.",
            "Beach entrance restrooms had broken taps, foul smell, and overflowing bins.",
        ]
        closers = [
            "We avoided swimming because of contamination concerns.",
            "Municipal cleaning teams should monitor water quality visibly every morning.",
            "Fell unwell after the first swim; water treatment urgently needs upgrading.",
        ]
    elif topic_key == "hotel_tariff_maintenance":
        openers = [
            f"Value for money at {vname} felt weak during peak week.",
            f"Room upkeep at {vname} did not match the high tariff.",
            f"Property maintenance needs serious attention in {area}.",
            f"Check-in and room condition left us disappointed at {vname}.",
        ]
        middles = [
            "Damp mould patches covered the bathroom wall and the AC smelled musty.",
            "Paid ₹5500+ per night for dated fittings, peeling paint, and weak hot water.",
            "Peak holiday room rates jumped sharply while housekeeping skipped fresh towels.",
            "Hidden mandatory gala dinner charges popped up only at final checkout.",
        ]
        closers = [
            "At these tariffs, Vietnam and Sri Lanka offer far better room standards.",
            "Humidity control, waterproofing, and faster check-in are urgently needed.",
            "Renovating the older wing bathrooms would easily lift guest ratings.",
        ]
    elif topic_key == "crowding_parking":
        openers = [
            f"Extreme crowds made reaching {vname} stressful.",
            f"Parking and narrow lane traffic near {vname} were chaotic.",
            f"Peak weekend volume overwhelmed infrastructure around {area}.",
            f"Access to {vname} badly needs organized crowd flow.",
        ]
        middles = [
            "We sat in bumper-to-bumper traffic for 40 minutes with zero shuttle parking.",
            "Chaotic unmarked queues at the jeep and entry counters dragged under hot sun.",
            "Scooters stopping mid-road for photos completely gridlocked the village lane.",
            "Overflowing tour coaches filled the dust lot and public toilets were dirty.",
        ]
        closers = [
            "Timed QR entry slots and EV park-and-ride shuttles would transform this spot.",
            "Shaded waiting bays and clear traffic marshals are long overdue.",
            "It feels far too congested compared to quieter corners of Goa.",
        ]
    elif topic_key == "service_pricing_value":
        openers = [
            f"Service pacing and bill transparency disappointed us at {vname}.",
            f"Pricing at {vname} now feels steep for what arrives on the table.",
            f"Hospitality slipped under weekend rush at {vname}.",
            f"Expected better value at a headline {area} spot like {vname}.",
        ]
        middles = [
            "Waited 45 minutes for a table despite booking, then starters arrived lukewarm.",
            "Market-rate seafood was billed without upfront pricing plus steep cover charges.",
            "Tiny ₹950 cocktails, heavy service charge, and rushed staff soured the evening.",
            "Slow kitchen turnaround during live-band nights left tables waiting an hour.",
        ]
        closers = [
            "Printed transparent menus and SMS waitlists would fix half the complaints.",
            "Overall dining spend rivals Mumbai fine-dining without matching hospitality.",
            "Training seasonal staff earlier would stabilize weekend service.",
        ]
    else:  # noise_touts
        openers = [
            f"Noise levels and persistent touts disturbed our evening near {vname}.",
            f"Peace and quiet were hard to find around {vname}.",
            f"Aggressive beach hawkers pressured guests constantly at {area}.",
            f"Late-night club audio spoilt sleep near {vname}.",
        ]
        middles = [
            "Heavy bass music pounded past 1 AM from nearby cliff clubs rattling windows.",
            "Roaming massage touts and hawkers interrupted sunset every ten minutes.",
            "Shouting water-sports brokers pushed inflated packages with no safety brief.",
            "Enforcement of the 10 PM outdoor sound limit felt nonexistent all weekend.",
        ]
        closers = [
            "Decibel monitors and visible Tourist Police patrols would restore balance.",
            "Licensed kiosk zones would stop aggressive touting along family beaches.",
            "Solo travellers and families need quieter evenings to relax.",
        ]
    return f"{rng.choice(openers)} {rng.choice(middles)} {rng.choice(closers)}"


def compose_positive_review(topic_key, venue, rng):
    vname = venue["name"]
    if topic_key == "culinary_craft":
        return rng.choice([
            f"Loved {vname} — extraordinary craft cocktails, local feni infusions, and warm Goan hospitality in a restored courtyard.",
            f"Classic excellence at {vname}: sublime Goan fish thali, crisp kingfish fry, and honest value across every course.",
            f"Brilliant live-fire plates and thoughtful regional flavors at {vname}. Easily one of India's best dining experiences right now.",
            f"Unhurried afternoon lunch magic at {vname} with seasonal plates, heritage house charm, and attentive pacing."
        ])
    if topic_key == "blue_flag_serenity":
        return rng.choice([
            f"Spotless Blue Flag sands at {vname} with clear water, gentle waves, lifeguards, and zero aggressive hawkers.",
            f"Peaceful crescent cove at {vname} perfect for sunrise kayaking, calm swims, and respectful eco-stays.",
            f"Quiet turtle sanctuary shoreline at {vname} — clean, safe, and restorative compared to crowded party belts."
        ])
    if topic_key == "luxury_hospitality":
        return rng.choice([
            f"Flawless warm service from gate to front desk at {vname}. Lush gardens, spotless rooms, and gracious staff.",
            f"Outstanding family resort at {vname} with effortless beach access, sparkling pools, and generous coastal breakfast.",
            f"Design-forward hospitality at {vname} delivering calm balconies, crisp housekeeping, and true coastal comfort."
        ])
    return rng.choice([
        f"Magical heritage charm at {vname} — pastel Indo-Portuguese lanes, bakeries, and engaging guides even in monsoon rain.",
        f"Emerald Western Ghats trails and misty views around {vname} prove Goa Beyond Beaches is thriving year-round.",
        f"Deeply serene spiritual and cultural setting at {vname} with warm community hospitality and well-kept grounds."
    ])


def build_corpus():
    venues = json.loads(VENUES_PATH.read_text())
    traveler_types = ["Domestic Family", "Domestic Group", "International Long-Stay", "Solo / Remote Worker"]
    traveler_weights_winter = [0.30, 0.32, 0.24, 0.14]
    traveler_weights_monsoon = [0.36, 0.34, 0.08, 0.22]

    reviews = []
    rid = 1

    # Distribute 480 reviews across all 12 months of 2026 (aligned to Goa seasonality)
    monthly_counts = [44, 38, 36, 32, 34, 34, 32, 34, 36, 42, 54, 64]  # Total = 480

    for m_idx, count in enumerate(monthly_counts):
        month = m_idx + 1
        t_weights = traveler_weights_monsoon if month in (6, 7, 8, 9) else traveler_weights_winter
        for _ in range(count):
            weights = [max(v["monthly_heat"][m_idx], 8) for v in venues]
            venue = rng.choices(venues, weights=weights, k=1)[0]

            neg_prob = min(max(1.0 - venue["sentiment"] * 0.85, 0.18), 0.72)
            if month in (11, 12, 1):
                neg_prob = min(neg_prob + 0.08, 0.78)
            is_negative = rng.random() < neg_prob

            if is_negative:
                eligible = [
                    k for k, cfg in NEGATIVE_TEMPLATES.items()
                    if venue["category"] in cfg["categories"]
                ]
                t_probs = []
                for k in eligible:
                    w = NEGATIVE_TEMPLATES[k]["months_weight"][m_idx]
                    if k == "water_sanitation" and venue.get("water_risk") and "High" in venue["water_risk"]:
                        w *= 2.8
                    if k == "taxi_transport" and venue["region"] == "North Goa":
                        w *= 1.4
                    if k == "crowding_parking" and venue["tier"] == "Legacy":
                        w *= 1.35
                    t_probs.append(w)
                topic_key = rng.choices(eligible, weights=t_probs, k=1)[0]
                tpl = NEGATIVE_TEMPLATES[topic_key]
                text = compose_negative_review(topic_key, venue, rng)
                rating = rng.choice(tpl["ratings"])
                sentiment_score = round(rng.uniform(-0.88, -0.22), 2)
                aspect_hint = topic_key
            else:
                eligible_pos = [
                    k for k, cfg in POSITIVE_TEMPLATES.items()
                    if venue["category"] in cfg["categories"]
                ]
                topic_key = rng.choice(eligible_pos)
                text = compose_positive_review(topic_key, venue, rng)
                rating = rng.choices([4, 5], weights=[0.30, 0.70], k=1)[0]
                sentiment_score = round(rng.uniform(0.42, 0.96), 2)
                aspect_hint = topic_key

            reviews.append({
                "id": f"REV-{rid:04d}",
                "date": f"2026-{month:02d}-{rng.randint(1, 28):02d}",
                "month": month,
                "venue_id": venue["id"],
                "venue_name": venue["name"],
                "category": venue["category"],
                "tier": venue["tier"],
                "region": venue["region"],
                "taluka": venue["taluka"],
                "traveler_type": rng.choices(traveler_types, weights=t_weights, k=1)[0],
                "rating": rating,
                "sentiment_score": sentiment_score,
                "text": text,
                "ground_truth_aspect": aspect_hint,
                "source": "Structured Corpus (modeled on 2025–2026 public themes)"
            })
            rid += 1

    payload = {
        "provenance": "structured_corpus_modeled_on_verified_2025_2026_themes",
        "disclaimer": (
            "Representative structured review corpus (n=480) synthesized across 37 real Goa venues "
            "to demonstrate real scikit-learn LDA/NMF topic modelling and Ollama LLM reporting out of the box. "
            "Connect GOOGLE_PLACES_API_KEY or drop your own OTA CSV/JSON export to analyze live raw reviews."
        ),
        "total_reviews": len(reviews),
        "year": 2026,
        "reviews": reviews
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    print(f"Wrote {len(reviews)} structured reviews to {OUT_PATH}")


if __name__ == "__main__":
    build_corpus()
