"""Synthetic card prices with known, planted effects.

Before trusting the event study on real data, check that it finds an effect
we put there on purpose. This builds a fake market of 40 cards over 240 days:
a shared hobby-wide trend, card-level noise, and three event types with
effects we choose. If event_study.py recovers roughly these numbers, the
method works; if not, the bug is in the code, not the market.

Nothing here is real data. The project page labels its chart as simulated.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Planted effect per event type: (peak log-return, days to peak, half-life of fade)
TRUE_EFFECTS = {
    "breakout game": (0.12, 2, 6),
    "injury": (-0.15, 1, 20),
    "trade": (0.05, 1, 10),
}


def effect_path(peak: float, ramp: int, half_life: float, days: int) -> np.ndarray:
    """Cumulative effect by day after an event: ramps up, then decays."""
    t = np.arange(days)
    rise = np.minimum(t / max(ramp, 1), 1.0)
    fade = np.where(t > ramp, 0.5 ** ((t - ramp) / half_life), 1.0)
    return peak * rise * (0.4 + 0.6 * fade)  # 40% of the jump sticks


def simulate(n_cards: int = 40, n_days: int = 240, events_per_type: int = 40, seed: int = 1):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2026-10-01", periods=n_days, freq="D")
    market = np.cumsum(rng.normal(0.0005, 0.01, n_days))
    base = np.log(rng.lognormal(3.5, 0.8, n_cards))
    noise = np.cumsum(rng.normal(0, 0.025, (n_days, n_cards)), axis=0)
    logp = base + market[:, None] + noise

    cards = pd.DataFrame({"card_id": [f"C{i:02d}" for i in range(n_cards)], "player_id": range(n_cards)})
    events = []
    for event_type, (peak, ramp, half) in TRUE_EFFECTS.items():
        for _ in range(events_per_type):
            player = int(rng.integers(n_cards))
            day0 = int(rng.integers(10, n_days - 30))
            path = effect_path(peak, ramp, half, n_days - day0)
            logp[day0:, player] += path
            events.append({"player_id": player, "date": dates[day0], "event_type": event_type})

    prices = pd.DataFrame(np.exp(logp), index=dates, columns=cards["card_id"])
    prices = prices.stack().rename("price").reset_index().rename(columns={"level_0": "date"})
    prices.columns = ["date", "card_id", "price"]
    # Card sales are sparse: drop 35% of days at random so the pipeline has to cope.
    prices = prices[rng.random(len(prices)) > 0.35].reset_index(drop=True)
    return prices, cards, pd.DataFrame(events)
