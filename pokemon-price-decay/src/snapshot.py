"""Save one day of Pokémon card prices for the sets we track.

No free source offers long daily price history, so this project builds its
own: run this once a day (by hand or with the GitHub Action in
.github/workflows/pokemon-snapshot.yml) and each run appends today's prices
to data/snapshots/<set_id>.csv.

Source: the TCGdex API (https://tcgdex.dev), free and keyless. Each card
response carries a "pricing" object with TCGplayer prices in USD, keyed by
TCGplayer variant ("normal", "holofoil", "reverseHolofoil"), and Cardmarket prices in EUR with
1/7/30-day averages. Prices are TCGdex's copy of the marketplaces' numbers,
so credit both TCGdex and TCGplayer when publishing charts.

Usage:
    python -m src.snapshot --find "30th Celebration"     # look up a set id
    python -m src.snapshot                               # snapshot every set in sets.txt
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import time
from pathlib import Path

import requests

API = "https://api.tcgdex.net/v2/en"
ROOT = Path(__file__).resolve().parent.parent
SETS_FILE = ROOT / "sets.txt"
OUT_DIR = ROOT / "data" / "snapshots"
FIELDS = [
    "date", "set_id", "card_id", "local_id", "name", "rarity", "variant",
    "tcg_market_usd", "tcg_low_usd", "tcg_mid_usd", "cm_trend_eur", "cm_avg7_eur",
]

session = requests.Session()
session.headers["User-Agent"] = "rsandan-pokemon-price-decay (portfolio project)"


def get(path: str, tries: int = 3):
    for attempt in range(tries):
        try:
            r = session.get(f"{API}{path}", timeout=20)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            if attempt == tries - 1:
                raise
            time.sleep(2 ** attempt)


def find_sets(query: str) -> list[dict]:
    q = query.lower()
    return [s for s in get("/sets") or [] if q in s.get("name", "").lower()]


def card_rows(card: dict, set_id: str, today: str) -> list[dict]:
    """One row per priced variant of a card."""
    pricing = card.get("pricing") or {}
    tcg = pricing.get("tcgplayer") or {}
    cm = pricing.get("cardmarket") or {}
    base = {
        "date": today, "set_id": set_id, "card_id": card.get("id"),
        "local_id": card.get("localId"), "name": card.get("name"), "rarity": card.get("rarity"),
    }
    rows = []
    # TCGdex keys variants by TCGplayer's names ("normal", "holofoil",
    # "reverseHolofoil", ...); read whatever is there instead of guessing.
    for variant, p in tcg.items():
        if not isinstance(p, dict) or p.get("marketPrice") is None:
            continue
        holo = variant != "normal"
        rows.append({
            **base, "variant": variant,
            "tcg_market_usd": p.get("marketPrice"), "tcg_low_usd": p.get("lowPrice"),
            "tcg_mid_usd": p.get("midPrice"),
            "cm_trend_eur": cm.get("trend-holo" if holo else "trend"),
            "cm_avg7_eur": cm.get("avg7-holo" if holo else "avg7"),
        })
    if not rows and cm:  # card only priced on Cardmarket
        rows.append({**base, "variant": "cardmarket-only", "tcg_market_usd": None, "tcg_low_usd": None,
                     "tcg_mid_usd": None, "cm_trend_eur": cm.get("trend"), "cm_avg7_eur": cm.get("avg7")})
    return rows


def snapshot_set(set_id: str, today: str, pause: float = 0.25) -> int:
    meta = get(f"/sets/{set_id}")
    if not meta:
        raise SystemExit(f"Set '{set_id}' not found. Try --find with part of its name.")
    out = OUT_DIR / f"{set_id}.csv"
    if out.exists() and f"\n{today}," in out.read_text():
        print(f"{set_id}: already saved for {today}, skipping")
        return 0
    rows = []
    for stub in meta.get("cards", []):
        card = get(f"/cards/{stub['id']}")
        if card:
            rows.extend(card_rows(card, set_id, today))
        time.sleep(pause)  # be polite to a free API
    new_file = not out.exists()
    with out.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        w.writerows(rows)
    print(f"{set_id}: {len(rows)} prices saved for {today}")
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--find", help="search set names, print ids, and exit")
    parser.add_argument("--set", action="append", help="set id to snapshot (repeatable); default: sets.txt")
    args = parser.parse_args()
    if args.find:
        for s in find_sets(args.find):
            print(f"{s['id']:<12} {s['name']}  ({s.get('cardCount', {}).get('total', '?')} cards)")
        return
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    set_ids = args.set or [l.split("#")[0].strip() for l in SETS_FILE.read_text().splitlines() if l.split("#")[0].strip()]
    today = dt.date.today().isoformat()
    for set_id in set_ids:
        snapshot_set(set_id, today)


if __name__ == "__main__":
    main()
