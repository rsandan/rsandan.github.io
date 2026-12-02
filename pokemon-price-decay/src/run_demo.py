"""Check the decay fit on simulated prices with known parameters.

    python -m src.run_demo

Builds 120 days of noisy daily prices for cards of four rarities, each
following the decay model with parameters we choose, then fits every card
and compares the recovered half-life and floor with the truth. Writes
data/demo_decay.json for the project page. Simulated data only.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .decay import by_rarity, fit_all, model

OUT = Path(__file__).resolve().parent.parent / "data" / "demo_decay.json"

# rarity: (median launch $, floor as share of launch, half-life days, cards)
TRUTH = {
    "Special Illustration Rare": (120.0, 0.55, 18.0, 12),
    "Illustration Rare": (25.0, 0.30, 10.0, 20),
    "Double Rare": (8.0, 0.15, 5.0, 25),
    "Rare": (3.0, 0.20, 4.0, 30),
}


def simulate(seed: int = 3, n_days: int = 120) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    days = np.arange(n_days)
    rows = []
    for rarity, (launch, ratio, half, n) in TRUTH.items():
        for i in range(n):
            L = launch * rng.lognormal(0, 0.5)
            F = L * ratio * rng.lognormal(0, 0.2)
            k = np.log(2) / (half * rng.lognormal(0, 0.25))
            price = model(days, L, F, k) * rng.lognormal(0, 0.06, n_days)
            seen = rng.random(n_days) > 0.15  # some days have no price
            for d, p in zip(days[seen], price[seen]):
                rows.append({"card_key": f"{rarity}:{i}", "name": f"{rarity} #{i}", "rarity": rarity,
                             "days": int(d), "price": float(p)})
    return pd.DataFrame(rows)


def main() -> None:
    df = simulate()
    fits = fit_all(df)
    summary = by_rarity(fits)
    print(f"{'rarity':<28}{'half-life true/fit':>22}{'floor ratio true/fit':>24}")
    out = {"simulated": True, "days": list(range(0, 121, 2)), "rarities": []}
    for rarity, (launch, ratio, half, _) in TRUTH.items():
        s = summary.loc[rarity]
        print(f"{rarity:<28}{half:>10.1f} / {s.median_half_life:<9.1f}{ratio:>12.2f} / {s.median_floor_ratio:.2f}")
        g = df[df.rarity == rarity].groupby("days")["price"].median()
        k = np.log(2) / s.median_half_life
        out["rarities"].append({
            "rarity": rarity,
            "observed": [round(float(g.get(d, np.nan)), 2) if d in g.index else None for d in out["days"]],
            "fitted": [round(float(model(d, s.median_launch, s.median_floor, k)), 2) for d in out["days"]],
            "half_life": round(float(s.median_half_life), 1),
            "floor_ratio": round(float(s.median_floor_ratio), 2),
            "settle_days": round(float(s.median_settle)),
            "cards": int(s.cards),
        })
    OUT.write_text(json.dumps(out))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
