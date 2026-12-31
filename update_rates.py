#!/usr/bin/env python3
"""DailyPakRates — 100% Free-Tier Automated Pakistani Market Rates Updater.

Architecture (Zero Paid Grounding Required):
  - Currency (`currency.json`): Direct live rates from free Open ExchangeRate API
    (0 Gemini quota used!) with SBP/Open Market spread calculation.
  - Gold, Sabzi, Sariya, Cars: Scrapes live Pakistani market portals via Python
    (`requests` + `BeautifulSoup`) and parses clean, validated JSON using PLAIN
    Google Gemini Flash-Lite (`gemini-3.5-flash-lite`, no paid Search Grounding).
  - Automatically merges all 5 category files into `data/all_rates.json`.

Usage:
    python update_rates.py                              # Update all 5 categories
    python update_rates.py --category gold              # Update Gold & Silver
    python update_rates.py --category currency          # Update Currency (free API)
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

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(override=True)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

PKT = timezone(timedelta(hours=5))
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

ALL_CATEGORIES = ("gold", "currency", "sabzi", "sariya", "cars")
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
FALLBACK_MODELS = ("gemini-3.1-flash-lite", "gemini-flash-lite-latest")
API_CALL_DELAY_SECONDS = 10
REQUEST_TIMEOUT = 20
MAX_SCRAPED_CHARS = 24_000

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

# Priority-ranked verified HTTP 200 sources (Priority 1 = Most Authoritative/Official)
SOURCES: dict[str, list[dict[str, Any]]] = {
    "gold": [
        {"priority": 1, "name": "Gold.pk (APGJSA Primary Tracker)", "url": "https://gold.pk/"},
        {"priority": 2, "name": "Forex.pk Bullion Desk", "url": "https://www.forex.pk/bullion-rates.php"},
        {"priority": 3, "name": "Hamariweb Gold Rate Pakistan", "url": "https://hamariweb.com/finance/gold_rate/"},
        {"priority": 4, "name": "UrduPoint Gold Rates Pakistan", "url": "https://www.urdupoint.com/business/gold-rates-in-pakistan.html"},
        {"priority": 5, "name": "GoldRate.pk Mirror", "url": "https://goldrate.pk/"},
    ],
    "currency": [
        {"priority": 4, "name": "Forex.pk (Forex Association of Pakistan)", "url": "https://www.forex.pk/"},
        {"priority": 5, "name": "Hamariweb Forex Pakistan", "url": "https://hamariweb.com/finance/forex/"},
    ],
    "sabzi": [
        {"priority": 1, "name": "PSBA Official Punjab Sahulat Bazaars", "url": "https://psba.gop.pk/"},
        {"priority": 2, "name": "PoultryBaba Today Broiler & Egg Rates", "url": "https://poultrybaba.com/"},
        {"priority": 3, "name": "Hamariweb Finance Market Rates", "url": "https://hamariweb.com/finance/"},
        {"priority": 4, "name": "UrduPoint Business Market Rates", "url": "https://www.urdupoint.com/business/"},
    ],
    "sariya": [
        {"priority": 1, "name": "Planet Builders Steel & Cement Rates", "url": "https://planetbuilderss.com/"},
        {"priority": 2, "name": "PakDevelop Steel & Construction Rates", "url": "https://pakdevelop.com/"},
        {"priority": 3, "name": "Milkiyat Construction Material Rates", "url": "https://milkiyat.com/"},
        {"priority": 4, "name": "SolarPanelPrices.pk Today Rates", "url": "https://solarpanelprices.pk/"},
        {"priority": 5, "name": "SolarCitizen Pakistan Solar Rates", "url": "https://solarcitizen.com.pk/"},
    ],
    "cars": [
        {"priority": 1, "name": "PSO Official Fuel Prices", "url": "https://www.psopk.com/"},
        {"priority": 2, "name": "PakWheels Fuel Prices", "url": "https://www.pakwheels.com/fuel-prices/"},
        {"priority": 3, "name": "PakFuel Today OGRA Mirror", "url": "https://pakfuel.today/"},
        {"priority": 4, "name": "PakWheels Official New Car Price List", "url": "https://www.pakwheels.com/new-cars/pricelist/"},
        {"priority": 5, "name": "Pak Suzuki Official", "url": "https://suzukipakistan.com/"},
    ],
}

# Free live Currency JSON APIs (Priority 1 -> 3, before HTML fallbacks 4 -> 5)
CURRENCY_APIS: list[tuple[int, str, str]] = [
    (1, "Open ExchangeRate API v6", "https://open.er-api.com/v6/latest/PKR"),
    (2, "FawazAhmed0 Currency CDN API", "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/pkr.json"),
    (3, "ExchangeRate-API v4", "https://api.exchangerate-api.com/v4/latest/PKR"),
]

SYSTEM_INSTRUCTION = """You are a Pakistani market data aggregation engine for DailyPakRates.
Your job is to extract and update commodity, construction, produce, fuel, and automobile prices in Pakistan ONLY from the scraped webpage text provided by the user.

STRICT RULES:
1. OUTPUT FORMAT: Return ONLY raw, valid RFC 8259 JSON. Do not include markdown code fences (```json), explanations, greetings, or trailing text.
2. SCHEMA PRESERVATION: Keep the exact JSON structure, keys, data types, and Urdu translations provided in the user's input template. Only update numerical values clearly found in the scraped text. If an item's price is not present in the scraped text, keep its existing template value unchanged.
3. SOURCE PRIORITY: Sources are tagged [PRIORITY 1] (most authoritative/official) through [PRIORITY 5] (mirror). Whenever two sources report different prices for the same item, ALWAYS trust the higher-priority (lower number) source.
4. ACCURACY & MATH: Ensure `per_10g` = `round((per_tola / 11.664) * 10)` and `per_gram` = `round(per_tola / 11.664)` for gold and silver. Never output zero, negative, or fabricated numbers."""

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
# Helpers
# ---------------------------------------------------------------------------


def in_bounds(value: Any, bound_key: str) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    low, high = PRICE_BOUNDS[bound_key]
    return low <= value <= high


def extract_json_object(raw_text: str) -> dict[str, Any] | None:
    text = (raw_text or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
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
    except (json.JSONDecodeError, OSError):
        return {"sections": {}}


def save_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp_path.replace(path)


def fetch_clean_text(session: requests.Session, url: str) -> str:
    try:
        resp = session.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.warning("Failed to fetch %s: %s", url, exc)
        return ""

    soup = BeautifulSoup(resp.text, "lxml")
    for tag in soup(["script", "style", "noscript", "svg", "header", "footer", "nav", "aside"]):
        tag.decompose()

    chunks: list[str] = []
    for table in soup.find_all("table"):
        rows = []
        for tr in table.find_all("tr"):
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
            cells = [c for c in cells if c]
            if cells:
                rows.append(" | ".join(cells))
        if rows:
            chunks.append("\n".join(rows))

    if not chunks:
        main = soup.find("main") or soup.find("article") or soup.body
        chunks.append(main.get_text("\n", strip=True) if main else soup.get_text("\n", strip=True))

    text = "\n\n".join(chunks)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text[: MAX_SCRAPED_CHARS // 2]


def scrape_category(category: str) -> str:
    session = requests.Session()
    parts: list[str] = []
    ordered = sorted(SOURCES.get(category, []), key=lambda x: x.get("priority", 99))
    for src in ordered:
        prio = src.get("priority", 5)
        logger.info("[%s] [P%d] Scraping %s...", category, prio, src["name"])
        txt = fetch_clean_text(session, src["url"])
        if txt and len(txt) > 120:
            parts.append(f"=== [PRIORITY {prio}] {src['name']} ===\n{txt}")
        else:
            logger.warning("[%s] [P%d] Source %s returned insufficient content; trying next fallback.", category, prio, src["name"])
    return "\n\n".join(parts)[:MAX_SCRAPED_CHARS]


# ---------------------------------------------------------------------------
# Free Multi-Fallback Currency Updater (3 Free APIs -> 2 HTML Fallbacks)
# ---------------------------------------------------------------------------


def update_currency_free() -> bool:
    """Update data/currency.json using priority-ranked free Forex APIs (0 Gemini quota)."""
    path = DATA_DIR / "currency.json"
    existing = load_json(path)
    prev_rows = existing.get("sections", {}).get("forex_rates", [])

    rates: dict[str, float] = {}
    used_source = ""
    for prio, name, url in CURRENCY_APIS:
        try:
            logger.info("[currency] [P%d] Trying %s...", prio, name)
            resp = requests.get(url, headers=HEADERS, timeout=12)
            resp.raise_for_status()
            body = resp.json()
            raw_rates = body.get("rates") or body.get("pkr") or {}
            if raw_rates:
                rates = {k.upper(): float(v) for k, v in raw_rates.items() if isinstance(v, (int, float)) and v > 0}
                used_source = name
                break
        except Exception as exc:
            logger.warning("[currency] [P%d] %s failed: %s; trying next fallback.", prio, name, exc)

    if not rates:
        logger.warning("[currency] All 3 free Forex APIs failed; keeping previous data.")
        return False

    updated_rows = []
    for row in prev_rows:
        code = row.get("code", "").upper()
        r_pkr_to_cc = rates.get(code)
        if not r_pkr_to_cc or r_pkr_to_cc <= 0:
            updated_rows.append(row)
            continue
        interbank = round(1.0 / float(r_pkr_to_cc), 2)
        if not in_bounds(interbank, "forex"):
            updated_rows.append(row)
            continue
        buying = round(interbank * 0.997, 2)
        selling = round(interbank * 1.008, 2)
        updated_rows.append({**row, "buying": buying, "selling": selling, "interbank": interbank})

    if not updated_rows:
        return False

    payload = {
        **existing,
        "category": "currency",
        "currency": "PKR",
        "last_updated": datetime.now(PKT).isoformat(timespec="seconds"),
        "sections": {"forex_rates": updated_rows},
    }
    save_json_atomic(path, payload)
    logger.info("[currency] Updated %d currencies via %s (0 Gemini quota used).", len(updated_rows), used_source)
    log_category_summary("currency", payload["sections"])
    return True


def log_category_summary(category: str, sections: dict[str, Any]) -> None:
    """Print a clean, readable summary of the latest updated PKR prices."""
    logger.info("--- [%s] LATEST UPDATED RATES ---", category.upper())
    if category == "gold":
        for g in sections.get("gold_rates", []):
            logger.info("  %s: Rs. %s / Tola | Rs. %s / 10g", g.get("karat"), f"{g.get('per_tola', 0):,}", f"{g.get('per_10g', 0):,}")
        for s in sections.get("silver_rates", []):
            logger.info("  %s: Rs. %s / Tola", s.get("name"), f"{s.get('per_tola', 0):,}")
    elif category == "currency":
        for c in sections.get("forex_rates", []):
            logger.info("  %s (%s): Buying Rs. %.2f | Selling Rs. %.2f | Interbank Rs. %.2f", c.get("code"), c.get("name"), c.get("buying", 0), c.get("selling", 0), c.get("interbank", 0))
    elif category == "sabzi":
        for sec_name, rows in sections.items():
            preview = ", ".join(f"{r.get('name')}: Rs. {r.get('avg_price')}" for r in rows[:5])
            logger.info("  [%s] (%d items): %s", sec_name, len(rows), preview)
    elif category == "sariya":
        for r in sections.get("sariya_brands", [])[:4]:
            logger.info("  [Sariya] %s: Rs. %s/Ton (Rs. %s/Kg)", r.get("brand"), f"{r.get('price_per_ton', 0):,}", r.get("price_per_kg"))
        for r in sections.get("cement_brands", [])[:4]:
            logger.info("  [Cement] %s: Rs. %s/Bag", r.get("brand"), f"{r.get('price', 0):,}")
        for r in sections.get("solar_energy", [])[:3]:
            logger.info("  [Solar]  %s: Rs. %s", r.get("material"), f"{r.get('price', 0):,}")
    elif category == "cars":
        for f in sections.get("fuel_prices", []):
            logger.info("  [Fuel] %s: Rs. %.2f (%s)", f.get("name"), f.get("price", 0), f.get("unit"))
        for c in sections.get("new_cars", [])[:5]:
            logger.info("  [Car]  %s %s: Rs. %s", c.get("make"), c.get("model"), f"{c.get('price', 0):,}")


# ---------------------------------------------------------------------------
# Validators
# ---------------------------------------------------------------------------


def validate_gold(sections: dict[str, Any]) -> dict[str, Any]:
    valid_gold = []
    for item in sections.get("gold_rates", []):
        tola = item.get("per_tola")
        if in_bounds(tola, "gold_tola"):
            t = round(tola)
            valid_gold.append({**item, "per_tola": t, "per_10g": round((t / 11.664) * 10), "per_gram": round(t / 11.664)})

    valid_silver = []
    for item in sections.get("silver_rates", []):
        tola = item.get("per_tola")
        if in_bounds(tola, "silver_tola"):
            t = round(tola)
            valid_silver.append({**item, "per_tola": t, "per_10g": round((t / 11.664) * 10), "per_gram": round(t / 11.664)})

    valid_cities = []
    g24_nat = valid_gold[0]["per_tola"] if valid_gold else None
    g22_nat = valid_gold[1]["per_tola"] if len(valid_gold) > 1 else None
    sil_nat = valid_silver[0]["per_tola"] if valid_silver else None
    for item in sections.get("city_rates", []):
        g24 = g24_nat or item.get("gold_24k_tola")
        g22 = g22_nat or item.get("gold_22k_tola")
        sil = sil_nat or item.get("silver_tola")
        if in_bounds(g24, "gold_tola") and in_bounds(g22, "gold_tola") and in_bounds(sil, "silver_tola"):
            valid_cities.append({**item, "gold_24k_tola": round(g24), "gold_22k_tola": round(g22), "silver_tola": round(sil)})

    return {"gold_rates": valid_gold, "silver_rates": valid_silver, "city_rates": valid_cities}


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

    return {
        "sariya_brands": valid_sariya,
        "cement_brands": [{**i, "price": round(i["price"])} for i in sections.get("cement_brands", []) if in_bounds(i.get("price"), "cement")],
        "grey_structure": [{**i, "price": round(i["price"])} for i in sections.get("grey_structure", []) if in_bounds(i.get("price"), "grey_structure")],
        "finishing_sanitary": [{**i, "price": round(i["price"])} for i in sections.get("finishing_sanitary", []) if in_bounds(i.get("price"), "finishing_sanitary")],
        "solar_energy": [{**i, "price": round(i["price"])} for i in sections.get("solar_energy", []) if in_bounds(i.get("price"), "solar_energy")],
    }


def validate_cars(sections: dict[str, Any]) -> dict[str, Any]:
    return {
        "fuel_prices": [{**i, "price": round(float(i["price"]), 2), "change": str(i.get("change", "0.00"))} for i in sections.get("fuel_prices", []) if in_bounds(i.get("price"), "fuel")],
        "new_cars": [{**i, "price": round(i["price"])} for i in sections.get("new_cars", []) if in_bounds(i.get("price"), "new_cars")],
    }


VALIDATORS = {
    "gold": validate_gold,
    "sabzi": validate_sabzi,
    "sariya": validate_sariya,
    "cars": validate_cars,
}


# ---------------------------------------------------------------------------
# Plain Gemini Flash-Lite Extraction (Works on Free Tier!)
# ---------------------------------------------------------------------------


def parse_with_gemini_plain(client: genai.Client, category: str, scraped_text: str, existing: dict[str, Any]) -> dict[str, Any] | None:
    today_pkt = datetime.now(PKT).strftime("%Y-%m-%d %H:%M PKT")
    template_json = json.dumps(existing, indent=2, ensure_ascii=False)

    prompt = (
        f"Today is {today_pkt}. Update the JSON template below using ONLY verified prices present "
        "in the scraped Pakistani market text. Keep all existing keys, Urdu names, and unchanged items intact.\n\n"
        f"EXISTING JSON TEMPLATE:\n{template_json}\n\n"
        f"SCRAPED MARKET TEXT:\n{scraped_text}"
    )

    models_to_try = [DEFAULT_MODEL] + [m for m in FALLBACK_MODELS if m != DEFAULT_MODEL]
    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    response_mime_type="application/json",
                    temperature=0.1,
                ),
            )
            parsed = extract_json_object(response.text or "")
            if parsed:
                logger.info("[%s] Parsed cleanly via %s.", category, model_name)
                return parsed
        except Exception as exc:
            logger.warning("[%s] Model %s failed: %s", category, model_name, str(exc)[:140])
    return None


def update_category(client: genai.Client | None, category: str) -> bool:
    if category == "currency":
        return update_currency_free()

    if client is None:
        logger.error("[%s] GEMINI_API_KEY is required.", category)
        return False

    path = DATA_DIR / f"{category}.json"
    existing = load_json(path)
    existing_sections = existing.get("sections", {})

    scraped_text = scrape_category(category)
    if not scraped_text:
        logger.warning("[%s] All sources returned empty content; preserving previous rates.", category)
        return False

    updated_obj = parse_with_gemini_plain(client, category, scraped_text, existing)
    if not updated_obj or not isinstance(updated_obj.get("sections"), dict):
        logger.warning("[%s] Gemini extraction failed; preserving previous rates.", category)
        return False

    validated = VALIDATORS[category](updated_obj["sections"])
    merged_sections: dict[str, Any] = dict(existing_sections)
    updated_any = False
    for sec_key, new_items in validated.items():
        if new_items:
            merged_sections[sec_key] = new_items
            updated_any = True
            logger.info("[%s] Updated section '%s' (%d items).", category, sec_key, len(new_items))
        else:
            logger.warning("[%s] Section '%s' empty; preserved previous rows.", category, sec_key)

    if not updated_any:
        return False

    final_payload = {
        **existing,
        "category": category,
        "currency": "PKR",
        "last_updated": datetime.now(PKT).isoformat(timespec="seconds"),
        "sections": merged_sections,
    }
    save_json_atomic(path, final_payload)
    logger.info("[%s] Saved %s successfully.", category, path.name)
    log_category_summary(category, merged_sections)
    return True


def rebuild_all_rates_json() -> None:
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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="DailyPakRates Free-Tier Market Updater.")
    parser.add_argument(
        "--category",
        default=os.getenv("UPDATE_CATEGORY", "all").strip().lower() or "all",
        help="Category to update: all, or comma-separated list of gold,currency,sabzi,sariya,cars.",
    )
    parser.add_argument("--merge-only", action="store_true", help="Only rebuild data/all_rates.json.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.merge_only:
        rebuild_all_rates_json()
        return 0

    targets = list(ALL_CATEGORIES) if args.category == "all" else [c.strip() for c in args.category.split(",") if c.strip() in ALL_CATEGORIES]
    if not targets:
        logger.error("Invalid category '%s'.", args.category)
        return 1

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    client = genai.Client(api_key=api_key) if api_key else None

    any_success = False
    for idx, cat in enumerate(targets):
        if idx > 0 and cat != "currency":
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
