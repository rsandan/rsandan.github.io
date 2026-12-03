"""One-time setup: log in to Spotify and print a refresh token.

Run this on your own computer, once:

    python spotify/get_refresh_token.py

It asks for your app's Client ID and Client Secret (from the Spotify
Developer Dashboard), opens Spotify's login page in your browser, catches
the redirect on http://127.0.0.1:8888/callback, and prints a refresh token.
Store all three values as GitHub repo secrets. Never commit them and never
paste them anywhere public; the refresh token works like a password for
your listening data.

In the dashboard, the app's Redirect URI must be exactly:
    http://127.0.0.1:8888/callback
(Spotify no longer accepts "localhost"; the loopback IP is required.)
"""

from __future__ import annotations

import base64
import getpass
import http.server
import os
import secrets
import threading
import urllib.parse
import webbrowser

import requests

REDIRECT = "http://127.0.0.1:8888/callback"
SCOPES = "user-read-recently-played user-top-read user-read-currently-playing"


def main() -> None:
    client_id = os.environ.get("SPOTIFY_CLIENT_ID") or input("Client ID: ").strip()
    client_secret = os.environ.get("SPOTIFY_CLIENT_SECRET") or getpass.getpass("Client Secret (hidden): ").strip()
    state = secrets.token_urlsafe(16)
    result: dict = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 (http.server naming)
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if query.get("state", [""])[0] != state:
                result["error"] = "state mismatch"
            elif "error" in query:
                result["error"] = query["error"][0]
            else:
                result["code"] = query.get("code", [""])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Done. You can close this tab and go back to the terminal.")
            threading.Thread(target=server.shutdown, daemon=True).start()

        def log_message(self, *args):  # keep the terminal quiet
            pass

    server = http.server.HTTPServer(("127.0.0.1", 8888), Handler)
    url = "https://accounts.spotify.com/authorize?" + urllib.parse.urlencode({
        "client_id": client_id, "response_type": "code", "redirect_uri": REDIRECT,
        "scope": SCOPES, "state": state,
    })
    print("Opening Spotify login. If nothing opens, visit:\n" + url)
    webbrowser.open(url)
    server.serve_forever()

    if "code" not in result:
        raise SystemExit(f"Login failed: {result.get('error', 'no code returned')}")

    auth = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    resp = requests.post(
        "https://accounts.spotify.com/api/token",
        data={"grant_type": "authorization_code", "code": result["code"], "redirect_uri": REDIRECT},
        headers={"Authorization": f"Basic {auth}"},
        timeout=20,
    )
    resp.raise_for_status()
    token = resp.json()["refresh_token"]
    print("\nRefresh token (treat it like a password):\n")
    print(token)
    print("\nAdd the three secrets to the repo, for example with the GitHub CLI:")
    print("  gh secret set SPOTIFY_CLIENT_ID --repo rsandan/rsandan.github.io")
    print("  gh secret set SPOTIFY_CLIENT_SECRET --repo rsandan/rsandan.github.io")
    print("  gh secret set SPOTIFY_REFRESH_TOKEN --repo rsandan/rsandan.github.io")
    print("Each command asks you to paste the value, so it never lands in your shell history.")


if __name__ == "__main__":
    main()
