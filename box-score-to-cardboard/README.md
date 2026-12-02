# Box Score to Cardboard

Does a 40-point game move a rookie card's price, and for how long? This project measures how the basketball card market reacts to on-court events (breakout games, injuries, trades) with an event study, the method finance uses to measure how stocks react to news.

**Status:** the method is built and tested on simulated data. Real price data is the next step.

## The question

Card prices are a public, real-money bet on a player's future. Collectors react to the same news a front office does, faster and with more emotion. Three things to measure:

1. How much does each kind of event move prices on average?
2. How long does the move last before it fades?
3. Does the market overreact to small samples (one big night) compared with lasting news (an injury, a trade to a bigger role)?

## Method

1. **Events.** `src/players.py` pulls game logs from stats.nba.com with `nba_api` and computes Hollinger's Game Score for every game. A game counts as a breakout (or a dud) when it is 2+ standard deviations from the player's own rolling 10-game baseline, using only earlier games. The event date is the day after the game, when the card market reacts. Injuries and trades go in `data/events_manual.csv` by hand.
2. **Abnormal returns.** `src/event_study.py` turns sparse sales into a daily price per card (median sale per day, carried forward for at most 7 quiet days), takes daily log returns, and subtracts an equal-weighted index of every tracked card. That strips out hobby-wide swings like the start of the season or a new product release.
3. **Cumulative abnormal return (CAR).** Abnormal returns are summed from 3 days before to 3 weeks after each event and averaged by event type. Confidence intervals come from resampling events, not days, since days inside one event aren't independent.

## Proving the method works first

`src/simulate.py` builds a fake market (40 cards, 240 days, 35% of days with no sales) and plants effects of known size: breakouts +12% that mostly fade, injuries -15% that mostly stick, trades +5%. `src/run_demo.py` runs the whole pipeline on it and checks the estimates against the planted values. On the default seed, day-7 estimates land within about one percentage point of the truth. The chart on the project page is this simulation, labeled as such.

## Data sources

| Source | Gives | Catch |
| --- | --- | --- |
| `nba_api` | Game logs | Rate limited; the code sleeps between calls |
| Paid price-history services (PriceCharting API, Card Ladder, Market Movers, etc.) | Sold-price history | Licenses usually allow analysis but not republishing raw rows, so publish charts and aggregates only |
| A hand-logged watchlist | Sold prices you record yourself | Slow, but yours to publish |
| eBay sold listings | The data behind most trackers | Scraping is likely against eBay's terms; their sold-price API is partner-only. Not used. |

Check each service's current terms before building on it.

## Layout

```
box-score-to-cardboard/
  index.html            project page (reads data/demo_car.json)
  src/event_study.py    abnormal returns, CAR, bootstrap intervals
  src/players.py        game logs and breakout detection (nba_api)
  src/prices.py         price source interface + CSV loader
  src/simulate.py       synthetic market with planted effects
  src/run_demo.py       end-to-end run on simulated data
  data/cards.csv        watchlist template: card_id -> player_id
  data/events_manual.csv  injuries and trades, by hand
```

## Run it

```
pip install -r requirements.txt
python -m src.run_demo                                   # simulated end-to-end check
python -m src.players --player-id <PLAYER_ID> --season 2026-27   # real breakout events
```

`player_id` is the stats.nba.com id (in the URL of a player's page on nba.com).

## Next steps

- Pick a watchlist: the 2026 rookie class, base and Silver Prizm, raw and PSA 10.
- Choose a licensed price source and collect a season of daily prices.
- First real results by event type, then raw vs graded and the overreaction question.
- Swap the equal-weighted market for a set-level index (Prizm vs Select vs Optic), since sets move differently.
