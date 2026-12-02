"""Find on-court events worth testing: breakout games and slumps.

Pulls game logs with nba_api (stats.nba.com) and flags games where a player's
Game Score is far above or below their own recent baseline. Using each
player's own baseline matters: 25 points is a normal night for a star and a
breakout for a bench rookie, and the card market prices surprise, not totals.

Injuries and trades are not in box scores. Add them to data/events_manual.csv
(columns: player_id, date, event_type) from the team's injury report or a
transaction log, and combine them with the output of breakout_events().

Usage:
    python -m src.players --player-id 1641705 --season 2026-27
"""

from __future__ import annotations

import argparse
import time

import pandas as pd


def game_score(df: pd.DataFrame) -> pd.Series:
    """John Hollinger's Game Score, one number per game for overall production."""
    return (
        df["PTS"]
        + 0.4 * df["FGM"]
        - 0.7 * df["FGA"]
        - 0.4 * (df["FTA"] - df["FTM"])
        + 0.7 * df["OREB"]
        + 0.3 * df["DREB"]
        + df["STL"]
        + 0.7 * df["AST"]
        + 0.7 * df["BLK"]
        - 0.4 * df["PF"]
        - df["TOV"]
    )


def fetch_game_log(player_id: int, season: str) -> pd.DataFrame:
    """One row per game for one player-season. Needs network access to stats.nba.com."""
    from nba_api.stats.endpoints import playergamelog  # imported here so tests run offline

    log = playergamelog.PlayerGameLog(player_id=player_id, season=season).get_data_frames()[0]
    time.sleep(0.6)  # stats.nba.com throttles fast callers
    log["GAME_DATE"] = pd.to_datetime(log["GAME_DATE"])
    log["player_id"] = player_id
    return log.sort_values("GAME_DATE").reset_index(drop=True)


def breakout_events(log: pd.DataFrame, window: int = 10, z: float = 2.0) -> pd.DataFrame:
    """Flag games more than `z` standard deviations from the player's rolling baseline.

    The baseline uses only earlier games (shifted by one), so a game is never
    compared against itself. The first few games of a season are skipped
    until there are at least 5 games of history.
    """
    log = log.sort_values("GAME_DATE").copy()
    log["gmsc"] = game_score(log)
    prior = log["gmsc"].shift(1).rolling(window, min_periods=5)
    log["gmsc_z"] = (log["gmsc"] - prior.mean()) / prior.std()
    hits = log[log["gmsc_z"].abs() >= z].copy()
    hits["event_type"] = hits["gmsc_z"].map(lambda v: "breakout game" if v > 0 else "dud game")
    # Cards react the day after a night game, so the event date is the next day.
    hits["date"] = hits["GAME_DATE"] + pd.Timedelta(days=1)
    return hits[["player_id", "date", "event_type", "gmsc", "gmsc_z"]]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--player-id", type=int, required=True)
    parser.add_argument("--season", default="2026-27")
    parser.add_argument("--out", default="data/events_auto.csv")
    args = parser.parse_args()
    events = breakout_events(fetch_game_log(args.player_id, args.season))
    events.to_csv(args.out, index=False)
    print(f"{len(events)} events written to {args.out}")


if __name__ == "__main__":
    main()
