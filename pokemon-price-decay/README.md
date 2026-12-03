# After the Pull: Pokémon Card Price Decay

New Pokémon cards open at hype prices and then fall. This project measures how fast they fall, where they settle, and whether rarity changes the curve, so a collector can tell when a card has bottomed out.

**Status:** daily price collection and the decay model are built and tested on simulated data. Real collection starts with 30th Celebration (released September 16, 2026).

## Why it's interesting

Spot checks on 30th Celebration show the shape. Several Pikachu Rares and the Pikachu ex Double Rare fell about 90% from launch week within six weeks, while the Mew ex Special Illustration Rare held roughly 30% of its launch price (sources on the project page). Two questions follow:

1. Is that pattern consistent across sets and rarities?
2. Can you tell, in real time, that a card has reached its floor?

## Model

```
price(t) = floor + (launch - floor) * exp(-k * t)
```

- `t`: days since release
- `floor / launch`: how much value a card keeps
- `ln(2) / k`: half-life of the drop, in days
- "near floor" day: when the remaining drop is under 10% of the floor

Fits are done in log space with `scipy.optimize.curve_fit`, so cheap and expensive cards weigh the same. Cards with fewer than 8 prices or under 3 weeks of history are skipped. Summaries use medians by rarity because a few hyped cards skew averages.

`src/run_demo.py` generates 87 simulated cards with known parameters and checks the fit recovers them. On the default seed, half-lives come back within about 1.5 days and keep-ratios within 0.02.

## Data

No free source keeps long daily history, so `src/snapshot.py` builds it: once a day it saves every card's price for each set in `sets.txt` to `data/snapshots/<set_id>.csv`.

- **Source:** [TCGdex API](https://tcgdex.dev), free and keyless. Card responses include TCGplayer prices (USD) by TCGplayer variant (`normal`, `holofoil`, `reverseHolofoil`: `marketPrice`, `lowPrice`, `midPrice`) and Cardmarket prices (EUR: `trend`, `avg7`, holo versions suffixed `-holo`).
- **Credit:** prices originate at TCGplayer and Cardmarket; credit both and TCGdex on published charts.
- **Alternatives:** pokemontcg.io (free key, TCGplayer and Cardmarket snapshots; the team is steering users toward its paid successor, Scrydex) and tcgcsv.com (a community nightly mirror of TCGplayer prices).

### Daily collection with GitHub Actions

`.github/workflows/pokemon-snapshot.yml` runs the snapshot and commits the new rows. It ships with manual runs only. To make it daily, uncomment the `schedule` block. Each run adds one commit to the repo, so expect a busy commit history once it's on.

## Run it

```
pip install -r requirements.txt
python -m src.run_demo                         # simulated check, writes data/demo_decay.json
python -m src.snapshot --find "30th Celebration"   # look up the set id
# put the id in sets.txt, then:
python -m src.snapshot                         # save today's prices
```

Fit real data once a set has 3+ weeks of snapshots:

```python
from src.decay import load_snapshots, fit_all, by_rarity
df = load_snapshots("data/snapshots/<set_id>.csv", release_date="2026-09-16")
print(by_rarity(fit_all(df)))
```

## Next steps

- Start daily collection on 30th Celebration and the next two English releases, from day one.
- First real fits by rarity.
- A "has it bottomed?" flag: within 10% of the fitted floor and a flat 7-day trend.
- Explain the floor with card features: Pokémon popularity, artist, pull rate.

Pokémon is a trademark of Nintendo, Creatures and GAME FREAK. This is an independent fan project.
