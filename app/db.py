"""SQLite persistence. An anonymous browser profile is for local development only."""
import os
import sqlite3
from pathlib import Path
import time

def connect():
    path = Path(os.environ.get("MOVIE_DB", Path(__file__).resolve().parents[1] / "movie_data.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn

def initialize():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS movie_state (
            profile TEXT NOT NULL,
            movie_id INTEGER NOT NULL,
            watched INTEGER NOT NULL DEFAULT 0,
            watchlist INTEGER NOT NULL DEFAULT 0,
            rating INTEGER,
            comment TEXT NOT NULL DEFAULT '',
            comment_sentiment TEXT,
            PRIMARY KEY (profile, movie_id)
        );
        CREATE TABLE IF NOT EXISTS dwell_events (
            profile TEXT NOT NULL,
            event_id TEXT NOT NULL,
            movie_id INTEGER NOT NULL,
            session_id TEXT NOT NULL,
            seconds INTEGER NOT NULL,
            created_at INTEGER NOT NULL,
            PRIMARY KEY (profile, event_id)
        );
        CREATE INDEX IF NOT EXISTS dwell_profile_movie ON dwell_events(profile, movie_id);
        """)

def states(profile):
    with connect() as db:
        return {r["movie_id"]: dict(r) for r in db.execute(
            "SELECT movie_id, watched, watchlist, rating, comment, comment_sentiment FROM movie_state WHERE profile=?", (profile,))}

def update_state(profile, movie_id, values):
    with connect() as db:
        db.execute("INSERT OR IGNORE INTO movie_state(profile, movie_id) VALUES (?, ?)", (profile, movie_id))
        # Only allow known columns; parameterize all user data.
        for key, value in values.items():
            if key in ("watched", "watchlist", "rating", "comment", "comment_sentiment"):
                db.execute(f"UPDATE movie_state SET {key}=? WHERE profile=? AND movie_id=?", (value, profile, movie_id))

def record_dwell(profile, movie_id, session_id, event_id, seconds):
    with connect() as db:
        db.execute(
            "INSERT OR IGNORE INTO dwell_events VALUES (?, ?, ?, ?, ?, ?)",
            (profile, event_id, movie_id, session_id, seconds, int(time.time())))

def dwell_totals(profile):
    # A long visit or repeated refresh cannot dominate the model: maximum 90 seconds
    # per session, then a maximum of 180 seconds per movie.
    with connect() as db:
        rows = db.execute("""
            SELECT movie_id, MIN(180, SUM(session_seconds)) AS seconds
            FROM (
                SELECT movie_id, session_id, MIN(90, SUM(seconds)) AS session_seconds
                FROM dwell_events WHERE profile=? GROUP BY movie_id, session_id
            ) GROUP BY movie_id
        """, (profile,))
        return {r["movie_id"]: r["seconds"] for r in rows}

def clear_dwell(profile):
    with connect() as db:
        db.execute("DELETE FROM dwell_events WHERE profile=?", (profile,))

def reset(profile):
    with connect() as db:
        db.execute("DELETE FROM movie_state WHERE profile=?", (profile,))
        db.execute("DELETE FROM dwell_events WHERE profile=?", (profile,))
