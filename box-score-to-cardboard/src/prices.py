"""Card price sources.

Getting clean daily sports card prices is the hard part of this project, so
every source is wrapped behind one small interface: load() returns a
DataFrame with columns date, card_id, price, source.

What exists today (check each one's terms before using it):
  - Your own CSV log: free and fully yours. Record sold prices you look up
    by hand for a small watchlist. Slow, but enough to prove the pipeline.
  - Paid price-history services (PriceCharting's API, Card Ladder, Market
    Movers and similar) sell sold-price history for sports cards. Read the
    license: most allow personal analysis and forbid republishing raw data,
    so publish charts and aggregates, not their rows.
  - eBay sold listings are the underlying source for most of the above.
    Scraping them is likely against eBay's terms, and eBay's own sold-price
    API is restricted to approved partners. Don't build on scraping.

Add a new source by subclassing PriceSource and returning the same columns.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

REQUIRED = ["date", "card_id", "price"]


class PriceSource:
    name = "base"

    def load(self) -> pd.DataFrame:  # pragma: no cover - interface
        raise NotImplementedError


@dataclass
class CsvPriceSource(PriceSource):
    """Reads a CSV of sales: date, card_id, price (one row per sale or per day)."""

    path: Path
    name: str = "csv"

    def load(self) -> pd.DataFrame:
        df = pd.read_csv(self.path, parse_dates=["date"])
        missing = [c for c in REQUIRED if c not in df.columns]
        if missing:
            raise ValueError(f"{self.path} is missing columns: {missing}")
        df = df[df["price"] > 0].copy()
        df["source"] = self.name
        return df[REQUIRED + ["source"]]


def load_cards(path: Path) -> pd.DataFrame:
    """Card catalog: card_id, player_id, player, year, set, parallel, grade."""
    return pd.read_csv(path)
