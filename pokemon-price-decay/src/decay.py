"""Fit a price-decay curve to each card and summarize by rarity.

The model: after release, a card's price falls toward a floor at a steady
rate, the way a new car loses value.

    price(t) = floor + (launch - floor) * exp(-k * t)

    t       days since the set's release
    launch  price at release (fitted, not just the first observation)
    floor   where the price settles
    k       decay rate; half-life = ln(2) / k days

Three numbers come out of each card that collectors actually care about:
how far it falls (floor / launch), how fast (half-life), and when it is
within 10% of the floor (a reasonable "buy window" signal).

Fitting happens in log space so a $300 chase card and a $1 rare count
equally; otherwise the expensive cards dominate the error.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit


def model(t, launch, floor, k):
    return floor + (launch - floor) * np.exp(-k * t)


def _log_model(t, log_launch, log_floor, k):
    return np.log(model(t, np.exp(log_launch), np.exp(log_floor), k))


def fit_card(days: np.ndarray, price: np.ndarray) -> dict | None:
    """Fit one card. Returns None when there is too little data to trust a fit."""
    ok = np.isfinite(price) & (price > 0)
    days, price = np.asarray(days)[ok], np.asarray(price)[ok]
    if len(days) < 8 or days.max() < 21:
        return None
    p0 = [np.log(price[:3].mean()), np.log(price[-5:].mean()), 0.05]
    bounds = ([np.log(0.01), np.log(0.01), 1e-4], [np.log(1e5), np.log(1e5), 1.0])
    try:
        (ll, lf, k), _ = curve_fit(_log_model, days, np.log(price), p0=p0, bounds=bounds, maxfev=5000)
    except (RuntimeError, ValueError):
        return None
    launch, floor = float(np.exp(ll)), float(np.exp(lf))
    resid = np.log(price) - _log_model(days, ll, lf, k)
    # Days until the remaining drop is under 10% of floor: (launch-floor)e^{-kt} = 0.1*floor
    gap = (launch - floor) / (0.1 * floor)
    settle = float(np.log(gap) / k) if gap > 1 else 0.0
    return {
        "launch": launch, "floor": floor, "k": float(k),
        "half_life_days": float(np.log(2) / k),
        "floor_ratio": floor / launch, "settle_days": settle,
        "rmse_log": float(np.sqrt(np.mean(resid ** 2))), "n_obs": int(len(days)),
    }


def load_snapshots(path, release_date: str, variant_pref=("holo", "normal", "reverse")) -> pd.DataFrame:
    """Read a snapshot CSV into card_key, rarity, days, price (TCGplayer market USD)."""
    df = pd.read_csv(path, parse_dates=["date"])
    df = df.dropna(subset=["tcg_market_usd"])
    df["days"] = (df["date"] - pd.Timestamp(release_date)).dt.days
    df["card_key"] = df["card_id"] + ":" + df["variant"]
    df["price"] = df["tcg_market_usd"]
    return df[["card_key", "name", "rarity", "variant", "days", "price"]]


def fit_all(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for key, g in df.groupby("card_key"):
        g = g.sort_values("days")
        fit = fit_card(g["days"].to_numpy(), g["price"].to_numpy())
        if fit:
            rows.append({"card_key": key, "name": g["name"].iloc[0], "rarity": g["rarity"].iloc[0], **fit})
    return pd.DataFrame(rows)


def by_rarity(fits: pd.DataFrame) -> pd.DataFrame:
    """Medians are used because a few hyped cards skew every average."""
    return (
        fits.groupby("rarity")
        .agg(cards=("card_key", "size"), median_launch=("launch", "median"),
             median_floor=("floor", "median"), median_floor_ratio=("floor_ratio", "median"),
             median_half_life=("half_life_days", "median"), median_settle=("settle_days", "median"))
        .sort_values("median_launch", ascending=False)
    )
