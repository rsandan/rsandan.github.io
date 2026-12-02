"""Find every card in a photo and flatten each one to a straight-on view.

A binder page photo has up to nine cards, shot at an angle, with sleeve
glare and the binder showing between pockets. Steps:

1. Edges: grayscale, blur, Canny, then dilate so broken card borders join up.
2. Shapes: keep contours that simplify to four corners, are big enough, and
   have roughly a trading card's shape (63 x 88 mm, ratio about 0.716).
3. Flatten: a perspective warp maps each four-corner shape to a fixed
   630 x 880 image, so every card reaches the matcher at the same size and
   angle no matter how the photo was taken.

Works with OpenCV only. Glare and cards touching edge to edge are the known
weak spots; see the README for the planned fixes.
"""

from __future__ import annotations

import cv2
import numpy as np

CARD_W, CARD_H = 630, 880
CARD_RATIO = CARD_W / CARD_H  # about 0.716


def order_corners(pts: np.ndarray) -> np.ndarray:
    """Sort four points as top-left, top-right, bottom-right, bottom-left."""
    pts = pts.reshape(4, 2).astype(np.float32)
    s, d = pts.sum(axis=1), np.diff(pts, axis=1).ravel()
    return np.array([pts[s.argmin()], pts[d.argmin()], pts[s.argmax()], pts[d.argmax()]], dtype=np.float32)


def find_cards(image: np.ndarray, min_area_frac: float = 0.01, ratio_tol: float = 0.18) -> list[np.ndarray]:
    """Return the ordered corners of each card-shaped quadrilateral, largest first."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(gray, 40, 120)
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=2)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    min_area = min_area_frac * image.shape[0] * image.shape[1]
    found = []
    for c in sorted(contours, key=cv2.contourArea, reverse=True):
        if cv2.contourArea(c) < min_area:
            break
        approx = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if len(approx) != 4 or not cv2.isContourConvex(approx):
            continue
        corners = order_corners(approx)
        w = (np.linalg.norm(corners[1] - corners[0]) + np.linalg.norm(corners[2] - corners[3])) / 2
        h = (np.linalg.norm(corners[3] - corners[0]) + np.linalg.norm(corners[2] - corners[1])) / 2
        ratio = min(w, h) / max(w, h)
        if abs(ratio - CARD_RATIO) <= ratio_tol:
            found.append(corners)
    return found


def flatten(image: np.ndarray, corners: np.ndarray) -> np.ndarray:
    """Warp one card to a straight-on CARD_W x CARD_H image (portrait)."""
    tl, tr, br, bl = corners
    if np.linalg.norm(tr - tl) > np.linalg.norm(bl - tl):  # card lying sideways: rotate corners
        corners = np.array([bl, tl, tr, br], dtype=np.float32)
    dst = np.array([[0, 0], [CARD_W - 1, 0], [CARD_W - 1, CARD_H - 1], [0, CARD_H - 1]], dtype=np.float32)
    return cv2.warpPerspective(image, cv2.getPerspectiveTransform(corners, dst), (CARD_W, CARD_H))


def extract_cards(image: np.ndarray) -> list[tuple[np.ndarray, np.ndarray]]:
    """(corners, flattened card) for every card found."""
    return [(c, flatten(image, c)) for c in find_cards(image)]
