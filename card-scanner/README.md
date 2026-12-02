# Snap and Price: Trading Card Scanner

Take one photo of a binder page and get back every card on it, identified and priced.

**Status:** detection, straightening, embedding and catalog matching work end to end on synthetic photos (9 of 9 cards on a tilted, noisy, glare-streaked page against a 60-card catalog). Next: a real catalog and real photos.

## Pipeline

1. **Detect** (`src/detect.py`): grayscale, blur, Canny edges, dilate, external contours. Keep shapes that simplify to four convex corners, cover at least 1% of the photo, and have a trading card's 63 x 88 mm proportions (short/long side about 0.716, with tolerance for perspective).
2. **Straighten** (`src/detect.py`): perspective-warp each card to 630 x 880, rotating sideways cards to portrait.
3. **Embed** (`src/embed.py`): `HashEmbedder` concatenates a 16 x 16 difference hash of the artwork window, a 12 x 4 hue/saturation histogram, and an 8 x 8 Lab layout grid, each normalized and weighted. Only the artwork is hashed for structure, since frames and text boxes look alike across a set. `ClipEmbedder` is an optional drop-in using pretrained OpenCLIP features.
4. **Match** (`src/catalog.py`): cosine similarity against one vector per catalog card. A few thousand cards is a single matrix product, so no vector database. Confidence comes from the margin between the top two matches.
5. **Price**: look the matched TCGdex card id up in the [pokemon-price-decay](../pokemon-price-decay/) snapshots.

## Why synthetic test data

Official card art is copyrighted and too heavy to commit, so `src/run_demo.py` draws 60 cards with random artwork inside a shared frame and text layout (like one set), places nine on a binder page, then tilts the camera and adds blur, noise and a glare streak. That proves the plumbing. Real photos are harder, and the main failure modes are known:

| Problem | Planned fix |
| --- | --- |
| Sleeve glare | CLIP embeddings; mask blown-out pixels before hashing |
| Same art, different printing (reverse holo, Silver Prizm) | Second-stage check on holo texture and the printed set number |
| Cards touching edge to edge | Use the binder's 3 x 3 grid as a prior to split merged shapes |
| Graded slabs | Detect the slab, crop to the card, OCR the label |
| Sports cards | No free official catalog; OCR serial numbers, build a catalog from my own scans |

## Run it

```
pip install -r requirements.txt
python -m src.run_demo                              # synthetic end-to-end test
python -m src.build_catalog --set <tcgdex_set_id>   # real catalog (images stay local, git-ignored)
python -m src.scan my_binder_page.jpg --catalog data/catalog_<set>.npz
```

Find a set id with `python -m src.snapshot --find "<set name>"` in `pokemon-price-decay`.

## Next steps

- Real 30th Celebration catalog, tested on my own binder photos.
- CLIP vs hash accuracy, broken down by sleeved/raw, glare and angle.
- Run in the browser with ONNX so scanning happens on the phone.

Pokémon is a trademark of Nintendo, Creatures and GAME FREAK. This is an independent fan project.
