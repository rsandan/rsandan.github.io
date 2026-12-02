"""Scan a real photo against a catalog.

    python -m src.scan photo.jpg --catalog data/catalog_<set>.npz

Prints each card found with its best match, similarity and confidence, and
saves <photo>_scanned.jpg with the outlines drawn. Prices come from the
pokemon-price-decay snapshots: look up the matched card_id there.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2

from .catalog import Catalog
from .detect import extract_cards
from .embed import HashEmbedder


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photo", type=Path)
    parser.add_argument("--catalog", type=Path, required=True)
    args = parser.parse_args()

    image = cv2.imread(str(args.photo))
    if image is None:
        raise SystemExit(f"Could not read {args.photo}")
    catalog, embedder = Catalog.load(args.catalog), HashEmbedder()
    found = extract_cards(image)
    print(f"{len(found)} card(s) found")
    for n, (corners, flat) in enumerate(found, 1):
        best, *rest = catalog.match(embedder.embed(flat))
        alts = ", ".join(r["card_id"] for r in rest)
        print(f"{n}. {best['card_id']}  similarity {best['similarity']:.3f}  confidence {best['confidence']}  (next: {alts})")
        cv2.polylines(image, [corners.astype("int32")], True, (80, 200, 80), 4)
    out = args.photo.with_name(args.photo.stem + "_scanned.jpg")
    cv2.imwrite(str(out), image)
    print(f"saved {out}")


if __name__ == "__main__":
    main()
