"""Build a reference catalog for one Pokémon set from TCGdex card images.

    python -m src.build_catalog --set <tcgdex_set_id>

Downloads each card's official image once into data/images/<set>/ (git
ignored; card art is copyrighted, so it stays local and out of the repo),
embeds it, and writes data/catalog_<set>.npz. Find set ids with the
pokemon-price-decay project: python -m src.snapshot --find "<set name>".
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import cv2
import numpy as np
import requests

from .catalog import Catalog
from .detect import CARD_H, CARD_W
from .embed import HashEmbedder

API = "https://api.tcgdex.net/v2/en"
DATA = Path(__file__).resolve().parent.parent / "data"


def fetch_image(url: str, dest: Path) -> np.ndarray | None:
    if not dest.exists():
        r = requests.get(url, timeout=30)
        if r.status_code != 200:
            return None
        dest.write_bytes(r.content)
        time.sleep(0.2)
    img = cv2.imread(str(dest))
    return None if img is None else cv2.resize(img, (CARD_W, CARD_H), interpolation=cv2.INTER_AREA)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--set", required=True, help="TCGdex set id")
    args = parser.parse_args()

    meta = requests.get(f"{API}/sets/{args.set}", timeout=20).json()
    img_dir = DATA / "images" / args.set
    img_dir.mkdir(parents=True, exist_ok=True)
    embedder, catalog = HashEmbedder(), Catalog()
    for stub in meta.get("cards", []):
        if not stub.get("image"):
            continue
        img = fetch_image(f"{stub['image']}/high.png", img_dir / f"{stub['localId']}.png")
        if img is not None:
            catalog.add(stub["id"], embedder.embed(img))
    out = DATA / f"catalog_{args.set}.npz"
    catalog.save(out)
    print(f"{len(catalog.ids)} cards embedded -> {out}")


if __name__ == "__main__":
    main()
