"""End-to-end test on synthetic cards: build a catalog, shoot a fake binder page, scan it.

    python -m src.run_demo

Real card images are copyrighted and too heavy for a portfolio repo, so the
demo draws its own: 60 cards with random artwork, a shared frame and a text
box, like cards from one set. It lays nine of them in a 3 x 3 binder page,
tilts the "camera", adds blur, noise and a glare streak, then runs
detect -> embed -> match and reports how many cards it identified.

Writes data/demo_scan.jpg (the photo with detected outlines and labels) and
data/demo_result.json for the project page.
"""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np

from .catalog import Catalog
from .detect import CARD_H, CARD_W, extract_cards
from .embed import HashEmbedder

DATA = Path(__file__).resolve().parent.parent / "data"


def fake_card(rng: np.random.Generator, idx: int) -> np.ndarray:
    card = np.full((CARD_H, CARD_W, 3), (60, 200, 235), np.uint8)  # shared yellow frame, BGR
    cv2.rectangle(card, (30, 30), (CARD_W - 30, CARD_H - 30), (235, 240, 245), -1)
    art = np.zeros((int(CARD_H * 0.42), int(CARD_W * 0.84), 3), np.uint8)
    art[:] = rng.integers(40, 220, 3)
    for _ in range(rng.integers(5, 10)):  # random shapes stand in for artwork
        color = tuple(int(c) for c in rng.integers(0, 255, 3))
        if rng.random() < 0.5:
            cv2.circle(art, tuple(int(v) for v in rng.integers(0, art.shape[1::-1])), int(rng.integers(20, 110)), color, -1)
        else:
            pts = rng.integers(0, art.shape[1::-1], (3, 2)).astype(np.int32)
            cv2.fillConvexPoly(art, pts, color)
    y0, x0 = int(CARD_H * 0.10), int(CARD_W * 0.08)
    card[y0:y0 + art.shape[0], x0:x0 + art.shape[1]] = art
    cv2.putText(card, f"Card {idx:03d}", (50, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (20, 20, 20), 2)
    for line in range(4):  # text box
        cv2.line(card, (60, 560 + line * 50), (CARD_W - 60 - int(rng.integers(0, 200)), 560 + line * 50), (90, 90, 90), 6)
    return card


def binder_photo(cards: list[np.ndarray], rng: np.random.Generator) -> np.ndarray:
    gap, scale = 40, 0.32
    cw, ch = int(CARD_W * scale), int(CARD_H * scale)
    page = np.full((3 * ch + 4 * gap, 3 * cw + 4 * gap, 3), (38, 34, 32), np.uint8)
    for i, card in enumerate(cards):
        r, c = divmod(i, 3)
        y, x = gap + r * (ch + gap), gap + c * (cw + gap)
        page[y:y + ch, x:x + cw] = cv2.resize(card, (cw, ch), interpolation=cv2.INTER_AREA)
    h, w = page.shape[:2]
    j = lambda: rng.uniform(-0.05, 0.05)  # camera tilt
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = np.float32([[w * (0.06 + j()), h * (0.04 + j())], [w * (0.95 + j()), h * (0.02 + j())],
                      [w * (0.98 + j()), h * (0.97 + j())], [w * (0.02 + j()), h * (0.95 + j())]])
    out_w, out_h = int(w * 1.04), int(h * 1.02)
    photo = cv2.warpPerspective(page, cv2.getPerspectiveTransform(src, dst), (out_w, out_h), borderValue=(70, 66, 62))
    glare = np.zeros_like(photo)
    cv2.line(glare, (0, int(out_h * 0.15)), (out_w, int(out_h * 0.55)), (70, 70, 70), 28)
    photo = cv2.add(photo, cv2.GaussianBlur(glare, (61, 61), 0))
    photo = cv2.GaussianBlur(photo, (3, 3), 0)
    noise = rng.normal(0, 6, photo.shape)
    return np.clip(photo.astype(np.float32) + noise, 0, 255).astype(np.uint8)


def main(seed: int = 11) -> None:
    rng = np.random.default_rng(seed)
    cards = [fake_card(rng, i) for i in range(60)]
    embedder, catalog = HashEmbedder(), Catalog()
    for i, card in enumerate(cards):
        catalog.add(f"card-{i:03d}", embedder.embed(card))

    on_page = rng.choice(60, 9, replace=False)
    photo = binder_photo([cards[i] for i in on_page], rng)
    found = extract_cards(photo)

    truth = {f"card-{i:03d}" for i in on_page}
    results, shown = [], photo.copy()
    for corners, flat in found:
        best = catalog.match(embedder.embed(flat))[0]
        hit = best["card_id"] in truth
        results.append({**best, "correct": hit})
        color = (80, 200, 80) if hit else (60, 60, 230)
        cv2.polylines(shown, [corners.astype(np.int32)], True, color, 3)
        x, y = corners[0].astype(int)
        label = best["card_id"].replace("card-", "#")
        cv2.rectangle(shown, (x, y), (x + 74, y + 26), color, -1)
        cv2.putText(shown, label, (x + 6, y + 19), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

    correct = sum(r["correct"] for r in results)
    DATA.mkdir(exist_ok=True)
    # Files for the interactive lab on the project page: the clean photo, the
    # detector's corners, and a sprite sheet of the 60-card catalog.
    cv2.imwrite(str(DATA / "demo_photo.jpg"), photo, [cv2.IMWRITE_JPEG_QUALITY, 85])
    thumbs = [cv2.resize(c, (90, 126), interpolation=cv2.INTER_AREA) for c in cards]
    sprite = np.vstack([np.hstack(thumbs[r * 10:(r + 1) * 10]) for r in range(6)])
    cv2.imwrite(str(DATA / "catalog_sprite.jpg"), sprite, [cv2.IMWRITE_JPEG_QUALITY, 88])
    lab = {"photo": [int(photo.shape[1]), int(photo.shape[0])], "sprite": {"cols": 10, "w": 90, "h": 126, "n": 60},
           "cards": [{"corners": np.round(c, 1).tolist(), "match": r["card_id"]} for (c, _), r in zip(found, results)]}
    (DATA / "demo_lab.json").write_text(json.dumps(lab))
    cv2.imwrite(str(DATA / "demo_scan.jpg"), shown, [cv2.IMWRITE_JPEG_QUALITY, 82])
    summary = {"simulated": True, "cards_on_page": 9, "cards_found": len(found),
               "identified": correct, "catalog_size": len(catalog.ids), "matches": results}
    (DATA / "demo_result.json").write_text(json.dumps(summary, indent=1))
    print(f"found {len(found)}/9 cards, identified {correct} correctly out of a 60-card catalog")


if __name__ == "__main__":
    main()
