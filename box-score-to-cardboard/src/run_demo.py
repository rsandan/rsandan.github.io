"""Run the full pipeline on simulated data and save results for the project page.

    python -m src.run_demo

Writes data/demo_car.json, which index.html reads, and prints how close the
estimated effects come to the planted ones.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .event_study import abnormal_returns, average_car, daily_price_panel, event_windows, to_percent
from .simulate import TRUE_EFFECTS, effect_path, simulate

OUT = Path(__file__).resolve().parent.parent / "data" / "demo_car.json"
PRE, POST = 3, 21


def main() -> None:
    prices, cards, events = simulate()
    panel = daily_price_panel(prices)
    paths = event_windows(abnormal_returns(panel), cards, events, pre=PRE, post=POST)
    summary = average_car(paths, n_boot=500)

    result = {"simulated": True, "days": list(range(-PRE, POST + 1)), "series": {}}
    print(f"{'event':<15}{'planted day 7':>15}{'estimated day 7':>18}")
    for event_type, grp in summary.groupby("event_type"):
        grp = grp.sort_values("day")
        planted = effect_path(*TRUE_EFFECTS[event_type], POST + 1)
        result["series"][event_type] = {
            "mean": to_percent(grp["mean_car"]).round(2).tolist(),
            "lo90": to_percent(grp["lo90"]).round(2).tolist(),
            "hi90": to_percent(grp["hi90"]).round(2).tolist(),
            "planted": [0.0] * PRE + ((np.exp(planted) - 1) * 100).round(2).tolist(),
            "n_events": int(grp["n_events"].iloc[0]),
        }
        est7 = result["series"][event_type]["mean"][PRE + 7]
        print(f"{event_type:<15}{(np.exp(planted[7]) - 1) * 100:>14.1f}%{est7:>17.1f}%")

    OUT.write_text(json.dumps(result))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
