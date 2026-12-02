"""Turn a flattened card image into a vector, so similar cards sit close together.

Two embedders share one interface (embed(image) -> unit-length vector):

HashEmbedder (default, no deep learning)
    Combines a difference hash of the artwork (structure), a hue/saturation
    histogram (color), and a coarse grid of the whole card (layout). Fast,
    tiny, and good at telling apart different artwork. Weak at cards that
    share art and differ only in small print: a reverse holo vs a normal
    printing, or a numbered parallel in sports cards.

ClipEmbedder (optional, `pip install open_clip_torch torch`)
    A pretrained image model's embedding. Much more robust to glare,
    sleeves and lighting. The planned default once the catalog is built.

Only the artwork box is hashed for structure, because the text box and
borders look nearly identical across a set and would drown out the signal.
"""

from __future__ import annotations

import cv2
import numpy as np

# Artwork window as fractions of a flattened card (x0, y0, x1, y1). Modern
# Pokémon card art sits roughly in the upper half; tune per card style.
ART_BOX = (0.08, 0.10, 0.92, 0.52)


def _unit(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v)
    return v / n if n else v


class HashEmbedder:
    name = "hash"

    def __init__(self, hash_size: int = 16, grid: int = 8):
        self.hash_size, self.grid = hash_size, grid

    def _art(self, card: np.ndarray) -> np.ndarray:
        h, w = card.shape[:2]
        x0, y0, x1, y1 = ART_BOX
        return card[int(y0 * h): int(y1 * h), int(x0 * w): int(x1 * w)]

    def embed(self, card: np.ndarray) -> np.ndarray:
        art = self._art(card)
        gray = cv2.cvtColor(art, cv2.COLOR_BGR2GRAY)
        small = cv2.resize(gray, (self.hash_size + 1, self.hash_size), interpolation=cv2.INTER_AREA)
        dhash = (small[:, 1:] > small[:, :-1]).astype(np.float32).ravel() * 2 - 1

        hsv = cv2.cvtColor(art, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [12, 4], [0, 180, 0, 256]).ravel()
        hist = np.sqrt(hist / max(hist.sum(), 1))  # Hellinger-style, tames big blocks of one color

        layout = cv2.resize(cv2.cvtColor(card, cv2.COLOR_BGR2LAB), (self.grid, self.grid), interpolation=cv2.INTER_AREA)
        layout = (layout.astype(np.float32).ravel() - 128) / 128

        return np.concatenate([_unit(dhash) * 1.0, _unit(hist) * 0.8, _unit(layout) * 0.6]).astype(np.float32) / np.sqrt(2.0)


class ClipEmbedder:
    """Optional: pretrained CLIP features. Heavy install, much better in the wild."""

    name = "clip"

    def __init__(self, model: str = "ViT-B-32", pretrained: str = "laion2b_s34b_b79k"):
        import open_clip  # noqa: imported lazily so the default path stays light
        import torch

        self.torch = torch
        self.model, _, self.preprocess = open_clip.create_model_and_transforms(model, pretrained=pretrained)
        self.model.eval()

    def embed(self, card: np.ndarray) -> np.ndarray:
        from PIL import Image

        img = self.preprocess(Image.fromarray(cv2.cvtColor(card, cv2.COLOR_BGR2RGB))).unsqueeze(0)
        with self.torch.no_grad():
            v = self.model.encode_image(img)[0].numpy()
        return _unit(v).astype(np.float32)
