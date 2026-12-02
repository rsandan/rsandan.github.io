"""The reference catalog: one embedding per known card, and nearest-neighbor search.

Build it once per set from official card images (TCGdex serves an image for
every card; each card's `image` field is a base URL, add "/high.png"). Save
it as a compressed .npz: vectors plus card ids. Matching a scanned card is
then a dot product against every row, which takes well under a millisecond
for a few thousand cards, so no vector database is needed at this scale.

Confidence comes from the gap between the best and second-best match. A
clear winner means a confident ID; a near tie means "check this one", which
is common for cards that share artwork across printings.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass
class Catalog:
    ids: list[str] = field(default_factory=list)
    vectors: np.ndarray | None = None

    def add(self, card_id: str, vector: np.ndarray) -> None:
        self.ids.append(card_id)
        v = vector[None, :].astype(np.float32)
        self.vectors = v if self.vectors is None else np.vstack([self.vectors, v])

    def match(self, vector: np.ndarray, k: int = 3) -> list[dict]:
        """Top-k matches with cosine similarity and a margin-based confidence."""
        sims = self.vectors @ vector
        top = np.argsort(-sims)[:k]
        best = float(sims[top[0]])
        second = float(sims[top[1]]) if len(top) > 1 else -1.0
        margin = best - second
        confidence = "high" if margin > 0.08 else "medium" if margin > 0.03 else "low"
        return [
            {"card_id": self.ids[i], "similarity": round(float(sims[i]), 4),
             "confidence": confidence if rank == 0 else None}
            for rank, i in enumerate(top)
        ]

    def save(self, path: Path) -> None:
        np.savez_compressed(path, ids=np.array(self.ids), vectors=self.vectors)

    @classmethod
    def load(cls, path: Path) -> "Catalog":
        data = np.load(path)
        return cls(ids=data["ids"].tolist(), vectors=data["vectors"])
