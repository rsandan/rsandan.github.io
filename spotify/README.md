# Spotify on rsandan.github.io

Two data sources, kept separate on purpose:

| | Live pipeline (this folder) | Extended Streaming History |
| --- | --- | --- |
| What | Last 50 plays, top tracks and artists | Every play on the account, ever |
| How | GitHub Action + Spotify Web API | One-time export from Spotify |
| Good for | "What I'm listening to" on the site | The real analysis project |

## 1. Live pipeline setup (once)

1. **Create the app.** At [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard), create an app (Development Mode needs Spotify Premium). Pick **Web API**. Set the Redirect URI to exactly `http://127.0.0.1:8888/callback`. Spotify rejects `localhost`.
2. **Get a refresh token** on your own computer:
   ```
   pip install requests
   python spotify/get_refresh_token.py
   ```
   Paste the Client ID and Secret when asked, log in, approve. It prints a refresh token.
3. **Save three repo secrets** (Settings → Secrets and variables → Actions, or the `gh secret set` commands the script prints): `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, `SPOTIFY_REFRESH_TOKEN`. Never commit these or paste them into chats or issues.
4. **Test it.** Actions tab → "Spotify listening" → Run workflow. It should commit `spotify/data/now.json` and `spotify/data/plays.csv`.
5. **Turn on the schedule** by uncommenting the `schedule` block in `.github/workflows/spotify.yml`. Every 3 hours keeps up with normal listening, since Spotify only returns the last 50 plays.

Scopes requested: `user-read-recently-played`, `user-top-read`, `user-read-currently-playing`.

### What lands on the site

`spotify/data/now.json`, readable from any page with `fetch("/spotify/data/now.json")`:

```json
{
  "updated": "2026-12-02T23:00:00+00:00",
  "recent": [{"played_at": "...", "name": "...", "artists": ["..."], "album": "...", "image": "...", "url": "..."}],
  "top_tracks": {"short_term": [...], "medium_term": [...]},
  "top_artists": {"short_term": [{"name": "...", "genres": ["..."], "image": "...", "url": "..."}], "medium_term": [...]}
}
```

`short_term` is roughly the last 4 weeks, `medium_term` roughly 6 months. `plays.csv` grows by every play the Action sees.

**Privacy:** this repo is public, so the data is too, including the time of every play. If that's more than you want to share, drop `played_at` from what the page shows, or switch the Action to write only the top lists.

## 2. Extended Streaming History

1. Go to Spotify **Account → Privacy settings → Download your data**.
2. Check **Extended streaming history** (not just "Account data"), then request it.
3. Confirm the email Spotify sends. Spotify says the export can take up to 30 days; it often arrives sooner.
4. You get JSON files with every play: timestamp, track, artist, milliseconds played, skip and shuffle flags, platform and more.

Keep the raw export out of this public repo (it includes IP-derived and device fields). Analyze it locally and publish only what you choose to.

## Limits to know (2026)

Development Mode apps need Premium, get one Client ID and up to five authorized users, and only a reduced set of endpoints. Recently played, top items and currently playing are still on Spotify's list of available endpoints. Audio features (danceability, energy, tempo) aren't available to new apps.
