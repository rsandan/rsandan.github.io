"""Event study: how do basketball card prices react to on-court events?

The core idea comes from finance. A stock's "abnormal return" is how much it
moved beyond what the whole market did that day. Here the "stock" is one
player's card and the "market" is an equal-weighted index of every card we
track. If a rookie's card jumps 12% the day after a 40-point game while the
whole hobby rose 2%, the abnormal return is about 10%.

Summing abnormal returns across a window around the event gives the
cumulative abnormal return (CAR). Averaging CARs across many events of the
same type (breakout game, injury, trade) tells us what that kind of event is
worth, and how long the effect lasts.

Inputs (pandas DataFrames):
    prices  columns: date, card_id, price            one row per card per day
    cards   columns: card_id, player_id              which player a card follows
    events  columns: player_id, date, event_type     from players.py or by hand

Everything here is plain pandas/numpy so it runs anywhere.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def daily_price_panel(prices: pd.DataFrame, max_gap_days: int = 7) -> pd.DataFrame:
    """Turn raw sales into a date x card table of prices.

    Card sales are sparse: a card might sell three times one day and not at
    all the next week. We take the median sale per card per day, then carry
    the last price forward for at most `max_gap_days` so one quiet day does
    not register as a crash. Longer gaps stay missing on purpose.
    """
    df = prices.copy()
    df["date"] = pd.to_datetime(df["date"]).dt.normalize()
    daily = df.groupby(["date", "card_id"])["price"].median().unstack("card_id")
    full_range = pd.date_range(daily.index.min(), daily.index.max(), freq="D")
    return daily.reindex(full_range).ffill(limit=max_gap_days)


def abnormal_returns(panel: pd.DataFrame) -> pd.DataFrame:
    """Daily log return of each card minus the equal-weighted market return."""
    log_ret = np.log(panel).diff()
    market = log_ret.mean(axis=1, skipna=True)
    return log_ret.sub(market, axis=0)


def event_windows(
    ar: pd.DataFrame,
    cards: pd.DataFrame,
    events: pd.DataFrame,
    pre: int = 3,
    post: int = 14,
) -> pd.DataFrame:
    """Cumulative abnormal return path for every (event, card) pair.

    Returns a long table: event_id, event_type, card_id, day (-pre..post), car.
    Day 0 is the event date. CAR is re-based so it equals 0 on day -1, which
    makes "what happened after" easy to read on a chart.
    """
    cards_by_player = cards.groupby("player_id")["card_id"].apply(list).to_dict()
    rows = []
    for event_id, ev in events.reset_index(drop=True).iterrows():
        day0 = pd.Timestamp(ev["date"]).normalize()
        for card_id in cards_by_player.get(ev["player_id"], []):
            if card_id not in ar.columns:
                continue
            window = ar[card_id].reindex(
                pd.date_range(day0 - pd.Timedelta(days=pre), day0 + pd.Timedelta(days=post))
            )
            if window.isna().mean() > 0.3:  # too little trading to trust
                continue
            car = window.fillna(0).cumsum()
            car = car - car.iloc[pre - 1] if pre > 0 else car
            for offset, value in zip(range(-pre, post + 1), car.values):
                rows.append(
                    {
                        "event_id": event_id,
                        "event_type": ev["event_type"],
                        "card_id": card_id,
                        "day": offset,
                        "car": value,
                    }
                )
    return pd.DataFrame(rows)


def average_car(
    paths: pd.DataFrame, n_boot: int = 1000, seed: int = 0
) -> pd.DataFrame:
    """Mean CAR by event type and day, with a bootstrap 90% interval.

    Resampling is done over events (not days), since days inside one event
    are not independent.
    """
    rng = np.random.default_rng(seed)
    out = []
    for event_type, grp in paths.groupby("event_type"):
        wide = grp.pivot_table(index=["event_id", "card_id"], columns="day", values="car")
        mat = wide.to_numpy()
        n = mat.shape[0]
        boot = np.stack([mat[rng.integers(0, n, n)].mean(axis=0) for _ in range(n_boot)])
        lo, hi = np.percentile(boot, [5, 95], axis=0)
        for i, day in enumerate(wide.columns):
            out.append(
                {
                    "event_type": event_type,
                    "day": int(day),
                    "mean_car": float(mat[:, i].mean()),
                    "lo90": float(lo[i]),
                    "hi90": float(hi[i]),
                    "n_events": n,
                }
            )
    return pd.DataFrame(out)


def to_percent(log_car: pd.Series) -> pd.Series:
    """Log CAR to a plain percent change (0.10 -> about +10.5%)."""
    return (np.exp(log_car) - 1) * 100
