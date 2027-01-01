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

MAX_HEALTHY_SOURCES = 4

# 10 Priority-ranked fallback sources per category (P1 = Most Official/Accurate -> P10 = Mirror)
SOURCES: dict[str, list[dict[str, Any]]] = {
    "gold": [
        {"priority": 1, "name": "Gold.pk (APGJSA Primary)", "url": "https://gold.pk/"},
        {"priority": 2, "name": "Forex.pk Bullion Desk", "url": "https://www.forex.pk/bullion-rates.php"},
        {"priority": 3, "name": "Hamariweb Gold Rate", "url": "https://hamariweb.com/finance/gold_rate/"},
        {"priority": 4, "name": "UrduPoint Gold Rates", "url": "https://www.urdupoint.com/business/gold-rates.html"},
        {"priority": 5, "name": "GoldRate.pk", "url": "https://goldrate.pk/"},
        {"priority": 6, "name": "GoldPriceZ Pakistan", "url": "https://goldpricez.com/pk/tola"},
        {"priority": 7, "name": "LivePriceOfGold Pakistan", "url": "https://www.livepriceofgold.com/pakistan-gold-price.html"},
        {"priority": 8, "name": "Business Recorder Markets", "url": "https://www.brecorder.com/markets"},
        {"priority": 9, "name": "Geo Business News", "url": "https://www.geo.tv/category/business"},
        {"priority": 10, "name": "Dawn Business", "url": "https://www.dawn.com/business"},
    ],
    "currency": [
        {"priority": 4, "name": "Forex.pk (Open Market)", "url": "https://www.forex.pk/"},
        {"priority": 5, "name": "Hamariweb Forex", "url": "https://hamariweb.com/finance/forex/"},
        {"priority": 6, "name": "UrduPoint Currency", "url": "https://www.urdupoint.com/business/currency-rates-in-pakistan.html"},
        {"priority": 7, "name": "SBP Official Portal", "url": "https://www.sbp.org.pk/"},
        {"priority": 8, "name": "XE USD to PKR", "url": "https://www.xe.com/currencyconverter/convert/?Amount=1&From=USD&To=PKR"},
        {"priority": 9, "name": "Wise USD to PKR", "url": "https://wise.com/gb/currency-converter/usd-to-pkr-rate"},
        {"priority": 10, "name": "Business Recorder Forex", "url": "https://www.brecorder.com/markets"},
    ],
    "sabzi": [
        {"priority": 1, "name": "PSBA Punjab Sahulat Bazaars", "url": "https://psba.gop.pk/"},
        {"priority": 2, "name": "PoultryBaba Broiler & Eggs", "url": "https://poultrybaba.com/"},
        {"priority": 3, "name": "AgroMaster Kissan Mandi", "url": "https://agromaster.pk/"},
        {"priority": 4, "name": "KisanKaPakistan Fertilizers", "url": "https://kisankapakistan.com.pk/"},
        {"priority": 5, "name": "ZaratGhar Galla Mandi", "url": "https://zaratghar.com/"},
        {"priority": 6, "name": "Hamariweb Finance Markets", "url": "https://hamariweb.com/finance/"},
        {"priority": 7, "name": "AMIS Punjab Official", "url": "http://www.amis.pk/ViewPrices.aspx?searchType=0&commodityId=1"},
        {"priority": 8, "name": "UrduPoint Business Rates", "url": "https://www.urdupoint.com/business/"},
        {"priority": 9, "name": "Pakistan Bureau of Statistics", "url": "https://www.pbs.gov.pk/"},
        {"priority": 10, "name": "Utility Stores Corporation", "url": "https://usc.org.pk/"},
    ],
    "sariya": [
        {"priority": 1, "name": "PlanetBuilders Steel & Cement", "url": "https://planetbuilderss.com/"},
        {"priority": 2, "name": "Zarea Commodities (Coal/Biomass/Chem)", "url": "https://zarea.com/"},
        {"priority": 3, "name": "SolarPanelPrices.pk", "url": "https://solarpanelprices.pk/"},
        {"priority": 4, "name": "PakDevelop Steel & Construction", "url": "https://pakdevelop.com/"},
        {"priority": 5, "name": "Milkiyat Construction Rates", "url": "https://milkiyat.com/"},
        {"priority": 6, "name": "SolarCitizen Pakistan", "url": "https://solarcitizen.com.pk/"},
        {"priority": 7, "name": "ElectSun Solar Engineering", "url": "https://electsunengineering.com/"},
        {"priority": 8, "name": "Amreli Steels Official", "url": "https://www.amrelisteels.com/"},
        {"priority": 9, "name": "Mughal Steel Official", "url": "https://www.mughalsteel.com/"},
        {"priority": 10, "name": "Hamariweb Finance", "url": "https://hamariweb.com/finance/"},
    ],
    "cars": [
        {"priority": 1, "name": "PSO Official Fuel Prices", "url": "https://www.psopk.com/"},
        {"priority": 2, "name": "PakWheels Fuel Prices", "url": "https://www.pakwheels.com/fuel-prices/"},
        {"priority": 3, "name": "LPGShop OGRA LPG Rates", "url": "https://lpgshop.pk/"},
        {"priority": 4, "name": "PakWheels New Bikes", "url": "https://www.pakwheels.com/bikes/"},
        {"priority": 5, "name": "Atlas Honda Official Bikes", "url": "https://www.atlashonda.com.pk/"},
        {"priority": 6, "name": "PakWheels New Car Pricelist", "url": "https://www.pakwheels.com/new-cars/pricelist/"},
        {"priority": 7, "name": "PakFuel.today OGRA", "url": "https://pakfuel.today/"},
        {"priority": 8, "name": "Pak Suzuki Official", "url": "https://suzukipakistan.com/"},
        {"priority": 9, "name": "Toyota Indus Official", "url": "https://toyota-indus.com/"},
        {"priority": 10, "name": "ProPakistani Auto", "url": "https://propakistani.pk/category/others/auto/"},
    ],
}

# Free live Currency JSON APIs (Priority 1 -> 3, followed by HTML fallbacks P4 -> P10)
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
3. SOURCE PRIORITY: Sources are tagged [PRIORITY 1] (most authoritative/official) through [PRIORITY 10] (mirror). Whenever two sources report different prices for the same item, ALWAYS trust the higher-priority (lower number) source.
4. ACCURACY & MATH: Ensure `per_10g` = `round((per_tola / 11.664) * 10)` and `per_gram` = `round(per_tola / 11.664)` for gold and silver. Never output zero, negative, or fabricated numbers.
5. NO CATEGORY CONFUSION: NEVER put High-Octane (HOBC) price into Petrol (Super), NEVER swap Petrol (Super) with High-Speed Diesel (HSD), and NEVER confuse international silver/10g rates with APGJSA Silver per Tola. Keep fuel `change` as a numeric float (e.g., 0.0, 1.0, -2.0)."""

PRICE_BOUNDS: dict[str, tuple[float, float]] = {
    "gold_tola": (100_000, 1_500_000),
    "silver_tola": (1_000, 25_000),
    "forex": (20, 2_500),
    "vegetables": (15, 3_000),
    "fruits": (30, 5_000),
    "chicken_eggs": (150, 2_500),
    "grocery_rashan": (80, 10_000),
    "kissan_mandi": (200, 40_000),
    "sariya_per_ton": (120_000, 650_000),
    "sariya_per_kg": (120, 650),
    "cement": (700, 4_000),
    "grey_structure": (20, 50_000),
    "finishing_sanitary": (50, 150_000),
    "solar_energy": (5_000, 1_500_000),
    "industrial_commodities": (30, 150_000),
    "fuel": (90, 25_000),
    "new_cars": (1_200_000, 60_000_000),
    "motorbikes": (100_000, 1_500_000),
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


def save_json_atomic(path: Path, payload: dict[str, Any], compare_key: str = "sections") -> bool:
    """Write to a temp file, verify valid JSON, compare against original, then atomically swap.

    Returns True if the original file was updated, False if data was unchanged or invalid.
    Always cleans up the temp file in a finally block so no leftover .tmp files remain.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".json.tmp")
    try:
        serialized = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        with open(tmp_path, "w", encoding="utf-8") as fh:
            fh.write(serialized)
            fh.flush()
            os.fsync(fh.fileno())

        # Re-read and verify temp file is 100% valid, uncorrupted JSON before touching original
        verified = json.loads(tmp_path.read_text(encoding="utf-8"))
        if not isinstance(verified, dict) or not verified.get(compare_key):
            logger.error("[atomic] Temp verification failed for %s; original file untouched.", path.name)
            return False

        # Compare new data vs existing data (ignoring last_updated timestamp)
        if path.exists():
            existing = load_json(path)
            if existing.get(compare_key) == verified.get(compare_key):
                logger.info("[atomic] No data change detected for %s; skipping write & deleting temp.", path.name)
                return False

        # Atomic replace: original file is never deleted or half-written
        tmp_path.replace(path)
        return True
    except Exception as exc:
        logger.error("[atomic] Safe write aborted for %s (%s); original file preserved.", path.name, exc)
        return False
    finally:
        # Always guarantee temp file cleanup if it was not atomically moved
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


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


def scrape_category(category: str) -> tuple[str, list[str]]:
    """Scrape priority-ranked sources (P1..P10), collecting up to MAX_HEALTHY_SOURCES."""
    session = requests.Session()
    parts: list[str] = []
    used_sources: list[str] = []
    ordered = sorted(SOURCES.get(category, []), key=lambda x: x.get("priority", 99))
    for src in ordered:
        if len(parts) >= MAX_HEALTHY_SOURCES:
            break
        prio = src.get("priority", 10)
        logger.info("[%s] [P%d] Scraping %s...", category, prio, src["name"])
        txt = fetch_clean_text(session, src["url"])
        if txt and len(txt) > 120:
            parts.append(f"=== [PRIORITY {prio}] {src['name']} ===\n{txt}")
            used_sources.append(f"[P{prio}] {src['name']}")
        else:
            logger.warning("[%s] [P%d] %s failed/empty; trying next fallback.", category, prio, src["name"])
    return "\n\n".join(parts)[:MAX_SCRAPED_CHARS], used_sources


# ---------------------------------------------------------------------------
# Free Multi-Fallback Currency Updater (3 Free APIs -> 7 HTML Fallbacks = 10 Total)
# ---------------------------------------------------------------------------


def update_currency_free() -> dict[str, Any]:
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
                used_source = f"[P{prio}] {name}"
                break
        except Exception as exc:
            logger.warning("[currency] [P%d] %s failed: %s; trying next fallback.", prio, name, exc)

    if not rates:
        logger.warning("[currency] All 3 free Forex APIs failed; keeping previous data.")
        return {"category": "currency", "status": "PRESERVED", "items": len(prev_rows), "sources": "None (Fallback Kept)", "method": "Zero-Overwrite"}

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
        return {"category": "currency", "status": "PRESERVED", "items": len(prev_rows), "sources": used_source, "method": "Zero-Overwrite"}

    payload = {
        **existing,
        "category": "currency",
        "currency": "PKR",
        "last_updated": datetime.now(PKT).isoformat(timespec="seconds"),
        "sections": {"forex_rates": updated_rows},
    }
    changed = save_json_atomic(path, payload, compare_key="sections")
    if not changed:
        return {"category": "currency", "status": "UNCHANGED", "items": len(updated_rows), "sources": used_source, "method": "Free Forex API (0 AI)"}
    logger.info("[currency] Updated %d currencies via %s (0 Gemini quota used).", len(updated_rows), used_source)
    log_category_summary("currency", payload["sections"])
    return {"category": "currency", "status": "UPDATED", "items": len(updated_rows), "sources": used_source, "method": "Free Forex API (0 AI)"}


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


def within_spike(new_val: float, old_val: float | None, max_pct: float = 0.20) -> bool:
    """Reject sudden single-run scraping outliers (e.g. HOBC confused with Petrol, or wrong silver unit)."""
    if not isinstance(old_val, (int, float)) or old_val <= 0:
        return True
    return abs(new_val - old_val) / old_val <= max_pct


def validate_gold(sections: dict[str, Any], existing_sections: dict[str, Any] | None = None) -> dict[str, Any]:
    prev_gold = {i.get("karat"): i for i in (existing_sections or {}).get("gold_rates", [])}
    prev_silver = {i.get("name"): i for i in (existing_sections or {}).get("silver_rates", [])}

    valid_gold = []
    for item in sections.get("gold_rates", []):
        tola = item.get("per_tola")
        old_item = prev_gold.get(item.get("karat"))
        old_tola = old_item.get("per_tola") if old_item else None
        if in_bounds(tola, "gold_tola") and within_spike(float(tola), old_tola, max_pct=0.15):
            t = round(tola)
            valid_gold.append({**item, "per_tola": t, "per_10g": round((t / 11.664) * 10), "per_gram": round(t / 11.664)})
        elif old_item:
            logger.warning("[gold] Spike/outlier rejected for %s (%s vs prev %s); keeping previous.", item.get("karat"), tola, old_tola)
            valid_gold.append(old_item)

    valid_silver = []
    for item in sections.get("silver_rates", []):
        tola = item.get("per_tola")
        old_item = prev_silver.get(item.get("name"))
        old_tola = old_item.get("per_tola") if old_item else None
        if in_bounds(tola, "silver_tola") and within_spike(float(tola), old_tola, max_pct=0.20):
            t = round(tola)
            valid_silver.append({**item, "per_tola": t, "per_10g": round((t / 11.664) * 10), "per_gram": round(t / 11.664)})
        elif old_item:
            logger.warning("[gold] Spike/outlier rejected for %s (%s vs prev %s); keeping previous.", item.get("name"), tola, old_tola)
            valid_silver.append(old_item)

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


def validate_sabzi(sections: dict[str, Any], existing_sections: dict[str, Any] | None = None) -> dict[str, Any]:
    out: dict[str, list[dict[str, Any]]] = {}
    for sec in ("vegetables", "fruits", "chicken_eggs", "grocery_rashan", "kissan_mandi"):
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


def validate_sariya(sections: dict[str, Any], existing_sections: dict[str, Any] | None = None) -> dict[str, Any]:
    valid_sariya = []
    for item in sections.get("sariya_brands", []):
        ton, kg = item.get("price_per_ton"), item.get("price_per_kg")
        if in_bounds(ton, "sariya_per_ton") and not in_bounds(kg, "sariya_per_kg"):
            kg = round(ton / 1000)
        elif in_bounds(kg, "sariya_per_kg") and not in_bounds(ton, "sariya_per_ton"):
            ton = round(kg * 1000)
        if in_bounds(ton, "sariya_per_ton") and in_bounds(kg, "sariya_per_kg"):
            kg_clean = round(kg)
            valid_sariya.append({**item, "price_per_ton": kg_clean * 1000, "price_per_kg": kg_clean})

    return {
        "sariya_brands": valid_sariya,
        "cement_brands": [{**i, "price": round(i["price"])} for i in sections.get("cement_brands", []) if in_bounds(i.get("price"), "cement")],
        "grey_structure": [{**i, "price": round(i["price"])} for i in sections.get("grey_structure", []) if in_bounds(i.get("price"), "grey_structure")],
        "finishing_sanitary": [{**i, "price": round(i["price"])} for i in sections.get("finishing_sanitary", []) if in_bounds(i.get("price"), "finishing_sanitary")],
        "solar_energy": [{**i, "price": round(i["price"])} for i in sections.get("solar_energy", []) if in_bounds(i.get("price"), "solar_energy")],
        "industrial_commodities": [{**i, "price": round(i["price"])} for i in sections.get("industrial_commodities", []) if in_bounds(i.get("price"), "industrial_commodities")],
    }


def validate_cars(sections: dict[str, Any], existing_sections: dict[str, Any] | None = None) -> dict[str, Any]:
    prev_fuel = {i.get("name"): i for i in (existing_sections or {}).get("fuel_prices", [])}
    prev_cars = {(i.get("make"), i.get("model")): i for i in (existing_sections or {}).get("new_cars", [])}
    prev_bikes = {(i.get("make"), i.get("model")): i for i in (existing_sections or {}).get("motorbikes", [])}

    valid_fuels = []
    for item in sections.get("fuel_prices", []):
        price = item.get("price")
        old_item = prev_fuel.get(item.get("name"))
        old_price = old_item.get("price") if old_item else None
        if in_bounds(price, "fuel") and within_spike(float(price), old_price, max_pct=0.15):
            new_p = round(float(price), 2)
            raw_chg = item.get("change", 0.0)
            try:
                chg = round(float(raw_chg), 2)
            except (TypeError, ValueError):
                chg = round(new_p - float(old_price), 2) if old_price else 0.0
            valid_fuels.append({**item, "price": new_p, "change": chg})
        elif old_item:
            logger.warning("[cars] Fuel spike/outlier rejected for %s (%s vs prev %s); keeping previous.", item.get("name"), price, old_price)
            valid_fuels.append(old_item)

    valid_cars = []
    for item in sections.get("new_cars", []):
        price = item.get("price")
        old_item = prev_cars.get((item.get("make"), item.get("model")))
        old_price = old_item.get("price") if old_item else None
        if in_bounds(price, "new_cars") and within_spike(float(price), old_price, max_pct=0.20):
            valid_cars.append({**item, "price": round(price)})
        elif old_item:
            logger.warning("[cars] Car spike/outlier rejected for %s %s (%s vs prev %s); keeping previous.", item.get("make"), item.get("model"), price, old_price)
            valid_cars.append(old_item)

    valid_bikes = []
    for item in sections.get("motorbikes", []):
        price = item.get("price")
        old_item = prev_bikes.get((item.get("make"), item.get("model")))
        old_price = old_item.get("price") if old_item else None
        if in_bounds(price, "motorbikes") and within_spike(float(price), old_price, max_pct=0.20):
            valid_bikes.append({**item, "price": round(price)})
        elif old_item:
            logger.warning("[cars] Bike spike/outlier rejected for %s %s (%s vs prev %s); keeping previous.", item.get("make"), item.get("model"), price, old_price)
            valid_bikes.append(old_item)

    return {"fuel_prices": valid_fuels, "new_cars": valid_cars, "motorbikes": valid_bikes}


VALIDATORS = {
    "gold": validate_gold,
    "sabzi": validate_sabzi,
    "sariya": validate_sariya,
    "cars": validate_cars,
}


# ---------------------------------------------------------------------------
# Plain Gemini Flash-Lite Extraction (Works on Free Tier!)
# ---------------------------------------------------------------------------


def parse_with_gemini_plain(client: genai.Client, category: str, scraped_text: str, existing: dict[str, Any]) -> tuple[dict[str, Any] | None, str]:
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
                return parsed, model_name
        except Exception as exc:
            logger.warning("[%s] Model %s failed: %s", category, model_name, str(exc)[:140])
    return None, "None"


def update_category(client: genai.Client | None, category: str) -> dict[str, Any]:
    if category == "currency":
        return update_currency_free()

    path = DATA_DIR / f"{category}.json"
    existing = load_json(path)
    existing_sections = existing.get("sections", {})
    prev_total = sum(len(v) for v in existing_sections.values() if isinstance(v, list))

    if client is None:
        logger.error("[%s] GEMINI_API_KEY is required.", category)
        return {"category": category, "status": "SKIPPED", "items": prev_total, "sources": "Missing API Key", "method": "None"}

    scraped_text, used_sources = scrape_category(category)
    src_summary = ", ".join(used_sources) if used_sources else "None (All Failed)"
    if not scraped_text:
        logger.warning("[%s] All 10 sources returned empty content; preserving previous rates.", category)
        return {"category": category, "status": "PRESERVED", "items": prev_total, "sources": src_summary, "method": "Zero-Overwrite"}

    updated_obj, used_model = parse_with_gemini_plain(client, category, scraped_text, existing)
    if not updated_obj or not isinstance(updated_obj.get("sections"), dict):
        logger.warning("[%s] Gemini extraction failed; preserving previous rates.", category)
        return {"category": category, "status": "PRESERVED", "items": prev_total, "sources": src_summary, "method": "Zero-Overwrite"}

    validated = VALIDATORS[category](updated_obj["sections"], existing_sections)
    merged_sections: dict[str, Any] = dict(existing_sections)
    updated_any = False
    for sec_key, new_items in validated.items():
        prev_items = existing_sections.get(sec_key, [])
        # Guard against partial writes / dropped items: never allow a section to shrink
        if new_items and len(new_items) >= len(prev_items):
            merged_sections[sec_key] = new_items
            updated_any = True
            logger.info("[%s] Verified section '%s' (%d items).", category, sec_key, len(new_items))
        elif new_items and len(new_items) < len(prev_items):
            logger.warning(
                "[%s] Section '%s' returned fewer items (%d < %d); preserving previous complete list.",
                category,
                sec_key,
                len(new_items),
                len(prev_items),
            )
        else:
            logger.warning("[%s] Section '%s' empty; preserved previous rows.", category, sec_key)

    if not updated_any:
        return {"category": category, "status": "PRESERVED", "items": prev_total, "sources": src_summary, "method": "Zero-Overwrite"}

    final_payload = {
        **existing,
        "category": category,
        "currency": "PKR",
        "last_updated": datetime.now(PKT).isoformat(timespec="seconds"),
        "sections": merged_sections,
    }
    changed = save_json_atomic(path, final_payload, compare_key="sections")
    new_total = sum(len(v) for v in merged_sections.values() if isinstance(v, list))
    if not changed:
        return {"category": category, "status": "UNCHANGED", "items": new_total, "sources": src_summary, "method": used_model}

    logger.info("[%s] Saved %s successfully.", category, path.name)
    log_category_summary(category, merged_sections)
    return {"category": category, "status": "UPDATED", "items": new_total, "sources": src_summary, "method": used_model}


def print_final_report_table(report_rows: list[dict[str, Any]]) -> None:
    """Print a clean ASCII table in logs showing which exact source updated each category."""
    if not report_rows:
        return
    headers = ("Category", "Status", "Items", "Data Sources Used (Priority Order)", "Engine / Model")
    rows = [
        (r["category"], r["status"], str(r["items"]), r["sources"], r["method"])
        for r in report_rows
    ]
    widths = [max(len(h), *(len(row[i]) for row in rows)) for i, h in enumerate(headers)]
    sep = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    fmt = "| " + " | ".join(f"{{:<{w}}}" for w in widths) + " |"

    lines = [
        "",
        "=== DAILYPAKRATES SOURCE & UPDATE REPORT (LOGS ONLY) ===",
        sep,
        fmt.format(*headers),
        sep,
        *(fmt.format(*row) for row in rows),
        sep,
        "",
    ]
    for line in lines:
        logger.info(line)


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
    changed = save_json_atomic(DATA_DIR / "all_rates.json", combined, compare_key="categories")
    if changed:
        logger.info("Rebuilt data/all_rates.json (%d categories).", len(combined["categories"]))
        # Keep sitemap.xml <lastmod> fresh with today's PKT date for search engine crawlers
        sitemap_path = BASE_DIR / "sitemap.xml"
        if sitemap_path.exists():
            today_str = datetime.now(PKT).strftime("%Y-%m-%d")
            sm_txt = sitemap_path.read_text(encoding="utf-8")
            updated_sm = re.sub(r"<lastmod>\d{4}-\d{2}-\d{2}</lastmod>", f"<lastmod>{today_str}</lastmod>", sm_txt)
            if updated_sm != sm_txt:
                sitemap_path.write_text(updated_sm, encoding="utf-8")
                logger.info("Updated sitemap.xml <lastmod> to %s.", today_str)
    else:
        logger.info("data/all_rates.json already up-to-date (no changes).")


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
    report_rows: list[dict[str, Any]] = []
    for idx, cat in enumerate(targets):
        if idx > 0 and cat != "currency":
            time.sleep(API_CALL_DELAY_SECONDS)
        try:
            res = update_category(client, cat)
            report_rows.append(res)
            if res.get("status") == "UPDATED":
                any_success = True
        except Exception as exc:
            logger.exception("[%s] Unexpected error: %s", cat, exc)
            report_rows.append({"category": cat, "status": "ERROR", "items": 0, "sources": str(exc)[:40], "method": "Error"})

    if any_success:
        rebuild_all_rates_json()
    else:
        logger.warning("No categories changed; previous valid rates preserved.")

    print_final_report_table(report_rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
