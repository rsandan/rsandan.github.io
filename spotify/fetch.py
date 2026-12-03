"""Pull my latest Spotify listening and save it for the website.

Runs in GitHub Actions on a schedule (see .github/workflows/spotify.yml),
or locally with the three secrets set as environment variables:

    SPOTIFY_CLIENT_ID=... SPOTIFY_CLIENT_SECRET=... SPOTIFY_REFRESH_TOKEN=... python spotify/fetch.py

Writes two files:
  data/now.json   a snapshot for the page: last 50 plays, top tracks and
                  artists for the last ~4 weeks and ~6 months
  data/plays.csv  every play the script has ever seen, one row each,
                  deduplicated by timestamp. Spotify's recently-played
                  endpoint only remembers 50 plays, so this file is how
                  history builds up over time.

Everything in data/ is public once committed, like the rest of this repo.
"""

from __future__ import annotations

import base64
import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

DATA = Path(__file__).resolve().parent / "data"
API = "https://api.spotify.com/v1"
PLAY_FIELDS = ["played_at", "track", "artists", "album", "duration_ms", "track_id", "context"]


def access_token() -> str:
    try:
        cid, secret, refresh = (os.environ[k] for k in ("SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET", "SPOTIFY_REFRESH_TOKEN"))
    except KeyError as missing:
        sys.exit(f"Missing secret {missing}. See spotify/README.md.")
    auth = base64.b64encode(f"{cid}:{secret}".encode()).decode()
    r = requests.post(
        "https://accounts.spotify.com/api/token",
        data={"grant_type": "refresh_token", "refresh_token": refresh},
        headers={"Authorization": f"Basic {auth}"},
        timeout=20,
    )
    if r.status_code != 200:
        sys.exit(f"Token refresh failed ({r.status_code}): {r.text[:200]}")
    return r.json()["access_token"]


def get(token: str, path: str, **params) -> dict:
    r = requests.get(f"{API}{path}", headers={"Authorization": f"Bearer {token}"}, params=params, timeout=20)
    if r.status_code == 429:
        sys.exit("Spotify rate limit hit; the next scheduled run will try again.")
    r.raise_for_status()
    return r.json()


def slim_track(t: dict) -> dict:
    images = (t.get("album") or {}).get("images") or []
    return {
        "id": t.get("id"),
        "name": t.get("name"),
        "artists": [a.get("name") for a in t.get("artists", [])],
        "album": (t.get("album") or {}).get("name"),
        "image": images[-2]["url"] if len(images) > 1 else (images[0]["url"] if images else None),
        "url": (t.get("external_urls") or {}).get("spotify"),
        "duration_ms": t.get("duration_ms"),
    }


def slim_artist(a: dict) -> dict:
    images = a.get("images") or []
    return {
        "id": a.get("id"),
        "name": a.get("name"),
        "genres": a.get("genres", []),
        "image": images[-2]["url"] if len(images) > 1 else (images[0]["url"] if images else None),
        "url": (a.get("external_urls") or {}).get("spotify"),
    }


def plays_from(recent: dict) -> list[dict]:
    rows = []
    for item in recent.get("items", []):
        t = item.get("track") or {}
        rows.append({
            "played_at": item.get("played_at"),
            "track": t.get("name"),
            "artists": "; ".join(a.get("name", "") for a in t.get("artists", [])),
            "album": (t.get("album") or {}).get("name"),
            "duration_ms": t.get("duration_ms"),
            "track_id": t.get("id"),
            "context": (item.get("context") or {}).get("type"),
        })
    return rows


def append_plays(rows: list[dict], path: Path) -> int:
    seen = set()
    if path.exists():
        with path.open(newline="") as f:
            seen = {r["played_at"] for r in csv.DictReader(f)}
    new = sorted((r for r in rows if r["played_at"] not in seen), key=lambda r: r["played_at"])
    if new:
        first = not path.exists()
        with path.open("a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=PLAY_FIELDS)
            if first:
                w.writeheader()
            w.writerows(new)
    return len(new)


def main() -> None:
    DATA.mkdir(exist_ok=True)
    token = access_token()
    recent = get(token, "/me/player/recently-played", limit=50)
    snapshot = {
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "recent": [{"played_at": i.get("played_at"), **slim_track(i.get("track") or {})} for i in recent.get("items", [])],
        "top_tracks": {
            span: [slim_track(t) for t in get(token, "/me/top/tracks", time_range=span, limit=20).get("items", [])]
            for span in ("short_term", "medium_term")
        },
        "top_artists": {
            span: [slim_artist(a) for a in get(token, "/me/top/artists", time_range=span, limit=20).get("items", [])]
            for span in ("short_term", "medium_term")
        },
    }
    (DATA / "now.json").write_text(json.dumps(snapshot, indent=1))
    added = append_plays(plays_from(recent), DATA / "plays.csv")
    print(f"Saved {len(snapshot['recent'])} recent plays ({added} new to plays.csv) and top lists.")


if __name__ == "__main__":
    main()
