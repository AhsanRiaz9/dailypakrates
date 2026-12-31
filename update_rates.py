#!/usr/bin/env python3
"""DailyPakRates — Automated Pakistani Market Rates Updater (Gemini + Google Search Grounding).

Updates each of the 5 category JSON files separately using Google Gemini API
with Google Search Grounding from official/verified Pakistani sources:
  - data/gold.json      (APGJSA Gold & Silver)
  - data/currency.json  (SBP Interbank & Forex Association Open Market)
  - data/sabzi.json     (PSBA, AMIS Punjab & Market Committee Lahore)
  - data/sariya.json    (PBS, Steel Mills, Cement, Grey Structure, Finishing & Solar)
  - data/cars.json      (OGRA/PSO Fuel & Pak Suzuki / Toyota Indus / Honda Atlas)

After updating, automatically merges all 5 categories into `data/all_rates.json`.

Usage:
    python update_rates.py                              # Update all 5 categories
    python update_rates.py --category gold              # Update only Gold & Silver
    python update_rates.py --category gold,currency     # Update Gold & Currency
    python update_rates.py --category sabzi             # Update Sabzi & Rashan
    python update_rates.py --category sariya            # Update Construction & Solar
    python update_rates.py --category cars              # Update Petrol & New Cars
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

PKT = timezone(timedelta(hours=5))
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

ALL_CATEGORIES = ("gold", "currency", "sabzi", "sariya", "cars")
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
FALLBACK_MODELS = ("gemini-3.1-flash-lite", "gemini-flash-lite-latest")
API_CALL_DELAY_SECONDS = 15

SYSTEM_INSTRUCTION = """You are a real-time financial and market data aggregation engine for Pakistan (DailyPakRates).
Your job is to verify and update commodity, currency, construction, produce, fuel, and automobile prices in Pakistan using Google Search grounding from official and verified Pakistani sources only.

STRICT RULES:
1. OUTPUT FORMAT: Return ONLY raw, valid RFC 8259 JSON. Do not include markdown code fences (```json), explanations, greetings, or trailing text.
2. SCHEMA PRESERVATION: Keep the exact JSON structure, keys, data types, and Urdu translations provided in the user's input template. Only update numerical values, `last_updated` timestamps (ISO 8601 format with +05:00 offset), and discontinued models if applicable.
3. VERIFIED SOURCES ONLY:
   - Gold & Silver: All Pakistan Gems and Jewellers Sarafa Association (APGJSA). Note: APGJSA sets a uniform national rate across major cities.
   - Currency (Forex): State Bank of Pakistan (SBP) for Interbank; Forex Association of Pakistan (forex.pk) for Open Market buying/selling.
   - Sabzi, Fruit & Chicken: Punjab Sahulat Bazaars Authority (psba.gop.pk), AMIS Punjab (amis.pk), and Market Committee Lahore.
   - Construction, Steel (Sariya) & Cement: Pakistan Bureau of Statistics (pbs.gov.pk) SPI reports and official steel mill/dealer price lists.
   - Solar Panels & Inverters: Verified Pakistani solar market distributors (e.g., Inverex, Longi, Jinko authorized dealers).
   - Fuel Prices: Oil and Gas Regulatory Authority (OGRA) / Pakistan State Oil (psopk.com).
   - New Cars: Official ex-factory price lists from Pak Suzuki, Toyota Indus (toyota-indus.com), and Honda Atlas (honda.com.pk).
4. ACCURACY & MATH: Ensure `per_10g` = `(per_tola / 11.664) * 10` and `per_gram` = `per_tola / 11.664` (rounded to nearest integer) for gold and silver. Never guess or hallucinate outdated rates."""

# Hard PKR sanity bounds (min, max) to block outlier glitches
PRICE_BOUNDS: dict[str, tuple[float, float]] = {
    "gold_tola": (100_000, 1_500_000),
    "silver_tola": (1_000, 25_000),
    "forex": (20, 2_500),
    "vegetables": (15, 3_000),
    "fruits": (30, 5_000),
    "chicken_eggs": (150, 2_500),
    "grocery_rashan": (80, 10_000),
    "sariya_per_ton": (120_000, 650_000),
    "sariya_per_kg": (120, 650),
    "cement": (700, 4_000),
    "grey_structure": (20, 50_000),
    "finishing_sanitary": (50, 150_000),
    "solar_energy": (5_000, 1_500_000),
    "fuel": (90, 700),
    "new_cars": (1_200_000, 60_000_000),
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("dailypakrates")


# ---------------------------------------------------------------------------
# JSON & Math Helpers
# ---------------------------------------------------------------------------


def in_bounds(value: Any, bound_key: str) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    low, high = PRICE_BOUNDS[bound_key]
    return low <= value <= high


def extract_json_object(raw_text: str) -> dict[str, Any] | None:
    """Clean accidental markdown fences and parse the outermost JSON object."""
    text = (raw_text or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        parsed = json.loads(text[start : end + 1])
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError as exc:
        logger.error("JSON decode error: %s", exc)
        return None


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"sections": {}}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Could not read %s: %s", path.name, exc)
        return {"sections": {}}


def save_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp_path.replace(path)


# ---------------------------------------------------------------------------
# Per-Category Validators & Math Enforcement
# ---------------------------------------------------------------------------


def validate_gold(sections: dict[str, Any]) -> dict[str, Any]:
    valid_gold = []
    for item in sections.get("gold_rates", []):
        tola = item.get("per_tola")
        if not in_bounds(tola, "gold_tola"):
            continue
        tola_int = round(tola)
        valid_gold.append(
            {
                **item,
                "per_tola": tola_int,
                "per_10g": round((tola_int / 11.664) * 10),
                "per_gram": round(tola_int / 11.664),
            }
        )

    valid_silver = []
    for item in sections.get("silver_rates", []):
        tola = item.get("per_tola")
        if not in_bounds(tola, "silver_tola"):
            continue
        tola_int = round(tola)
        valid_silver.append(
            {
                **item,
                "per_tola": tola_int,
                "per_10g": round((tola_int / 11.664) * 10),
                "per_gram": round(tola_int / 11.664),
            }
        )

    valid_cities = []
    for item in sections.get("city_rates", []):
        g24 = item.get("gold_24k_tola")
        g22 = item.get("gold_22k_tola")
        sil = item.get("silver_tola")
        if in_bounds(g24, "gold_tola") and in_bounds(g22, "gold_tola") and in_bounds(sil, "silver_tola"):
            valid_cities.append(
                {
                    **item,
                    "gold_24k_tola": round(g24),
                    "gold_22k_tola": round(g22),
                    "silver_tola": round(sil),
                }
            )

    return {"gold_rates": valid_gold, "silver_rates": valid_silver, "city_rates": valid_cities}


def validate_currency(sections: dict[str, Any]) -> dict[str, Any]:
    valid_fx = []
    for item in sections.get("forex_rates", []):
        b, s, ib = item.get("buying"), item.get("selling"), item.get("interbank")
        if in_bounds(b, "forex") and in_bounds(s, "forex") and in_bounds(ib, "forex"):
            valid_fx.append(
                {
                    **item,
                    "buying": round(float(b), 2),
                    "selling": round(float(s), 2),
                    "interbank": round(float(ib), 2),
                }
            )
    return {"forex_rates": valid_fx}


def validate_sabzi(sections: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, list[dict[str, Any]]] = {}
    for sec in ("vegetables", "fruits", "chicken_eggs", "grocery_rashan"):
        valid = []
        for item in sections.get(sec, []):
            mn, mx, avg = item.get("min_price"), item.get("max_price"), item.get("avg_price")
            if not (in_bounds(mn, sec) and in_bounds(mx, sec)):
                continue
            if mn > mx:
                mn, mx = mx, mn
            if not isinstance(avg, (int, float)) or not (mn <= avg <= mx):
                avg = round((mn + mx) / 2)
            valid.append({**item, "min_price": round(mn), "max_price": round(mx), "avg_price": round(avg)})
        out[sec] = valid
    return out


def validate_sariya(sections: dict[str, Any]) -> dict[str, Any]:
    valid_sariya = []
    for item in sections.get("sariya_brands", []):
        ton, kg = item.get("price_per_ton"), item.get("price_per_kg")
        if in_bounds(ton, "sariya_per_ton") and not in_bounds(kg, "sariya_per_kg"):
            kg = round(ton / 1000)
        elif in_bounds(kg, "sariya_per_kg") and not in_bounds(ton, "sariya_per_ton"):
            ton = round(kg * 1000)
        if in_bounds(ton, "sariya_per_ton") and in_bounds(kg, "sariya_per_kg"):
            valid_sariya.append({**item, "price_per_ton": round(ton), "price_per_kg": round(kg)})

    valid_cement = [
        {**i, "price": round(i["price"])}
        for i in sections.get("cement_brands", [])
        if in_bounds(i.get("price"), "cement")
    ]
    valid_grey = [
        {**i, "price": round(i["price"])}
        for i in sections.get("grey_structure", [])
        if in_bounds(i.get("price"), "grey_structure")
    ]
    valid_fin = [
        {**i, "price": round(i["price"])}
        for i in sections.get("finishing_sanitary", [])
        if in_bounds(i.get("price"), "finishing_sanitary")
    ]
    valid_solar = [
        {**i, "price": round(i["price"])}
        for i in sections.get("solar_energy", [])
        if in_bounds(i.get("price"), "solar_energy")
    ]
    return {
        "sariya_brands": valid_sariya,
        "cement_brands": valid_cement,
        "grey_structure": valid_grey,
        "finishing_sanitary": valid_fin,
        "solar_energy": valid_solar,
    }


def validate_cars(sections: dict[str, Any]) -> dict[str, Any]:
    valid_fuel = [
        {**i, "price": round(float(i["price"]), 2), "change": str(i.get("change", "0.00"))}
        for i in sections.get("fuel_prices", [])
        if in_bounds(i.get("price"), "fuel")
    ]
    valid_cars = [
        {**i, "price": round(i["price"])}
        for i in sections.get("new_cars", [])
        if in_bounds(i.get("price"), "new_cars")
    ]
    return {"fuel_prices": valid_fuel, "new_cars": valid_cars}


VALIDATORS = {
    "gold": validate_gold,
    "currency": validate_currency,
    "sabzi": validate_sabzi,
    "sariya": validate_sariya,
    "cars": validate_cars,
}


# ---------------------------------------------------------------------------
# Gemini Grounded Live Fetch
# ---------------------------------------------------------------------------


def fetch_grounded_category(client: genai.Client, category: str, existing: dict[str, Any]) -> dict[str, Any] | None:
    """Query Gemini API with Google Search Grounding for one category template."""
    today_pkt = datetime.now(PKT).strftime("%Y-%m-%d %H:%M %Z")
    template_json = json.dumps(existing, indent=2, ensure_ascii=False)

    user_prompt = (
        f"Fetch the latest live prices in Pakistan as of today ({today_pkt}) and return the updated JSON "
        "using the exact schema below. Verify every single price against current official Pakistani market "
        "rates via Google Search.\n\n"
        f"{template_json}"
    )

    models_to_try = [DEFAULT_MODEL] + [m for m in FALLBACK_MODELS if m != DEFAULT_MODEL]
    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    tools=[types.Tool(google_search=types.GoogleSearch())],
                    temperature=0.1,
                ),
            )
            raw_text = (response.text or "").strip()
            if not raw_text:
                logger.error("[%s] %s returned empty response.", category, model_name)
                continue
            parsed = extract_json_object(raw_text)
            if parsed:
                return parsed
        except Exception as exc:
            logger.warning("[%s] Model %s failed: %s", category, model_name, exc)
    logger.error("[%s] All Gemini models failed.", category)
    return None


def update_category(client: genai.Client, category: str) -> bool:
    """Update a single category file with Zero-Overwrite Protection."""
    path = DATA_DIR / f"{category}.json"
    existing = load_json(path)
    existing_sections = existing.get("sections", {})

    logger.info("[%s] Fetching live grounded rates via %s...", category, DEFAULT_MODEL)
    updated_obj = fetch_grounded_category(client, category, existing)
    if not updated_obj or not isinstance(updated_obj.get("sections"), dict):
        logger.warning("[%s] Invalid or empty response. Preserving previous rates.", category)
        return False

    validated = VALIDATORS[category](updated_obj["sections"])

    # Zero-Overwrite Protection: merge section-by-section
    merged_sections: dict[str, Any] = dict(existing_sections)
    updated_any = False
    for sec_key, new_items in validated.items():
        if new_items:
            merged_sections[sec_key] = new_items
            updated_any = True
            logger.info("[%s] Updated section '%s' (%d items).", category, sec_key, len(new_items))
        else:
            prev_count = len(existing_sections.get(sec_key, []))
            logger.warning("[%s] Section '%s' returned 0 valid items; preserved %d previous rows.", category, sec_key, prev_count)

    if not updated_any:
        logger.warning("[%s] No sections passed validation; file untouched.", category)
        return False

    final_payload = {
        **existing,
        "category": category,
        "currency": "PKR",
        "last_updated": datetime.now(PKT).isoformat(timespec="seconds"),
        "source": updated_obj.get("source") or existing.get("source", ""),
        "sections": merged_sections,
    }
    save_json_atomic(path, final_payload)
    logger.info("[%s] Saved %s successfully.", category, path.name)
    return True


def rebuild_all_rates_json() -> None:
    """Merge all 5 individual category JSON files into data/all_rates.json."""
    combined: dict[str, Any] = {
        "site": "DailyPakRates",
        "currency": "PKR",
        "last_updated": datetime.now(PKT).isoformat(timespec="seconds"),
        "categories": {},
    }
    for cat in ALL_CATEGORIES:
        p = DATA_DIR / f"{cat}.json"
        if p.exists():
            combined["categories"][cat] = load_json(p)
    save_json_atomic(DATA_DIR / "all_rates.json", combined)
    logger.info("Rebuilt data/all_rates.json (%d categories).", len(combined["categories"]))


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="DailyPakRates Gemini Grounded Market Updater.")
    parser.add_argument(
        "--category",
        default=os.getenv("UPDATE_CATEGORY", "all").strip().lower() or "all",
        help="Category to update: all, or comma-separated list of gold,currency,sabzi,sariya,cars.",
    )
    parser.add_argument(
        "--merge-only",
        action="store_true",
        help="Only rebuild data/all_rates.json from existing individual category files.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.merge_only:
        rebuild_all_rates_json()
        return 0

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        logger.error("GEMINI_API_KEY environment variable is not set.")
        return 1

    if args.category == "all":
        targets = list(ALL_CATEGORIES)
    else:
        targets = [c.strip() for c in args.category.split(",") if c.strip() in ALL_CATEGORIES]
        if not targets:
            logger.error("Invalid category '%s'. Valid: all, %s", args.category, ", ".join(ALL_CATEGORIES))
            return 1

    client = genai.Client(api_key=api_key)
    any_success = False
    for idx, cat in enumerate(targets):
        if idx > 0:
            logger.info("Waiting %ds before next category to stay safely within Gemini RPM limits...", API_CALL_DELAY_SECONDS)
            time.sleep(API_CALL_DELAY_SECONDS)
        try:
            if update_category(client, cat):
                any_success = True
        except Exception as exc:
            logger.exception("[%s] Unexpected error: %s", cat, exc)

    if any_success:
        rebuild_all_rates_json()
    else:
        logger.warning("No categories changed; previous valid rates preserved.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
