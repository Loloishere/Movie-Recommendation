# FilmTrail — behavior-based movie recommendation system

Original portfolio project starter: collect explicit and implicit feedback, store it in SQLite, and provide personalized movie rankings. The first version is an interpretable content-based baseline; this is **not yet a trained LightGCN model**.

## Run locally

Requires Python 3.10 or later. From the extracted project directory, on WSL/macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

On Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Visit http://127.0.0.1:8000. No API keys or external database are required. FastAPI's interactive API documentation is at http://127.0.0.1:8000/docs.

## Try these behaviors

1. Open **Interstellar** and rate it 5 out of 5.
2. Mark it as watched; the recommendation list excludes watched movies.
3. Visit **For you** and see science-fiction titles move higher and the learned genre profile.
4. Rate another movie 1 or 2 out of 5 to see a negative preference.
5. Save a movie to your watchlist, write a personal comment with an optional sentiment label, and return to **My movies**.
6. Enable **Track reading time**, open a movie's detail page and remain on it for more than 10 seconds. Then return to **For you**. The app estimates reading time while the page is visible, focused, and recently active. It sends short samples to the API. Reading-time is a weak signal; disable it or delete previously collected samples at any time.

## Architecture

```text
Browser UI
   | movie state, dwell event
   v
FastAPI REST API
   |
   v
SQLite: movie_state + dwell_events
   |
   v
Behavior-aware content-based ranking
   |
   v
Personalized movie list + explanation
```

## Initial scoring

Each movie contributes a signed weight to its genres. Explicit ratings override implicit activity for that movie. Labeled comment sentiment overrides weaker browsing signals when there is no rating. Unlabeled comments have no preference weight. Watched status is a weak consumption signal, not evidence of liking the movie.

| Feedback | Weight |
| --- | ---: |
| 1 star | -4 |
| 2 stars | -2 |
| 3 stars | 0 |
| 4 stars | +2 |
| 5 stars | +4 |
| Positive / neutral / negative comment label, when unrated | +1 / 0 / -1 |
| Watchlist, when no explicit feedback | +1.5 |
| Watched, when no explicit feedback | +0.25 |
| Reading time, when no explicit feedback | 0 to +1 |

Reading time contributes only after 10 seconds, saturates at 90 seconds of effective exposure, and is capped per visit and per movie server-side. Duplicate dwell event IDs are ignored.

We distribute each signal's weight equally among the movie's genres, then average a candidate's genre affinity scores to rank it. We exclude watched and rated movies from the candidate set. With no preference data, the demo catalog is ordered alphabetically. The weights are provisional design choices, not learned or validated performance claims.

## API

API calls require an `X-Profile-Id` UUID header (the frontend generates one and stores it in the browser).

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /api/movies | List or search movies |
| GET | /api/movies/{id} | Detail and current user state |
| PATCH | /api/movies/{id} | Update watched, watchlist, rating, comment or comment sentiment |
| POST | /api/movies/{id}/dwell | Store a small reading-time sample |
| GET | /api/recommendations | Return ranked movies, reasons and genre affinity |
| DELETE | /api/dwell | Delete recorded reading-time samples |
| DELETE | /api/profile | Reset all preferences for the profile |

Dwell event bodies include `event_id`, `session_id` (UUIDs) and `seconds` (1–15). Movie-state changes persist across reloads. SQLite is initialized automatically at startup.

## Structure

```text
movie-recommendation-system/
├── app/
│   ├── main.py           # FastAPI and routes
│   ├── db.py             # SQLite tables and queries
│   ├── catalog.py        # Small curated demo movie catalog
│   └── recommender.py    # Behavior weights and candidate ranking
├── web/
│   ├── index.html        # Navigation and application shell
│   ├── app.js            # Movie pages, feedback and reading timer
│   └── style.css
├── tests/
│   └── test_app.py
├── requirements.txt
└── requirements-dev.txt
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

Tests verify basic routing, data validation, rating-driven rank changes, weak watched and explicit comment-sentiment signals, capped and idempotent dwell events, and browser-profile isolation/reset. Browser timing depends on focus and browser scheduling; tests exercise the API rather than the exact client-side timing.

## Next steps

1. Add persistent movie metadata and import MovieLens, then map its IDs to a movie information provider using authorized metadata access.
2. Build real authenticated accounts; use server-side identity rather than a client-supplied profile UUID. Add production access controls and privacy settings before deploying publicly.
3. Expand the data pipeline into append-only events, recording explicit and implicit feedback and timestamps.
4. Implement an independent PyTorch LightGCN baseline. Use per-user chronological splits; build the training graph from training interactions only, exclude already-seen movies when evaluating, and report Recall@K and NDCG@K on held-out interactions.
5. Train on positive signals with BPR (or weighted objectives), keeping explicit dislikes separate from missing feedback.
6. Use movie embeddings and content-based profiles for new users. Compare the hybrid model against the content baseline and popularity baseline.
7. Experiment with comment sentiment as a separate weak feature. Validate it first; users can write negative, neutral or sarcastic comments.
8. Migrate the client to Next.js if desired, then deploy a containerized PostgreSQL-backed service.

## Limitations

This is a local single-server development prototype, using 24 movies and original brief plot summaries, not a full movie database. Comments are personal notes, not a public discussion system. It has no user authentication, no shared social comments, no automatic natural-language sentiment analysis, no collaborative training, no external poster data, and no objective recommendation quality measurements yet. Active dwell time is estimated, not proof of user interest. Browser identity is a demo convenience, not access control; do not expose this app to the public internet as-is. No coursework notebook source was copied into this starter.
