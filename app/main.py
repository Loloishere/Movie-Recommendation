from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID
from fastapi import FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from . import db
from .catalog import MOVIES, BY_ID
from .recommender import recommend

@asynccontextmanager
async def lifespan(app):
    db.initialize()
    yield

app = FastAPI(title="FilmTrail", version="0.1.0", lifespan=lifespan)
Profile = Annotated[UUID, Header(alias="X-Profile-Id")]

class StateUpdate(BaseModel):
    watched: bool | None = None
    watchlist: bool | None = None
    rating: int | None = Field(default=None, ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)
    comment_sentiment: Literal['positive', 'neutral', 'negative'] | None = None

class DwellEvent(BaseModel):
    event_id: UUID
    session_id: UUID
    seconds: int = Field(ge=1, le=15)

def movie_or_404(movie_id):
    if movie_id not in BY_ID:
        raise HTTPException(404, "Movie not found")
    return BY_ID[movie_id]

@app.get("/api/movies")
def movies(profile: Profile, q: str = ""):
    states = db.states(str(profile))
    q = q.strip().lower()
    return [{**m, "state": states.get(m["id"], {})} for m in MOVIES
            if not q or q in (m["title"] + " " + " ".join(m["genres"])).lower()]

@app.get("/api/movies/{movie_id}")
def movie(movie_id: int, profile: Profile):
    return {**movie_or_404(movie_id), "state": db.states(str(profile)).get(movie_id, {})}

@app.patch("/api/movies/{movie_id}")
def update(movie_id: int, payload: StateUpdate, profile: Profile):
    movie_or_404(movie_id)
    values = payload.model_dump(exclude_unset=True)
    for k in ("watched", "watchlist", "comment"):
        if k in values and values[k] is None:
            raise HTTPException(422, f"{k} cannot be null")
    db.update_state(str(profile), movie_id, values)
    return db.states(str(profile)).get(movie_id, {})

@app.post("/api/movies/{movie_id}/dwell")
def dwell(movie_id: int, payload: DwellEvent, profile: Profile):
    movie_or_404(movie_id)
    db.record_dwell(str(profile), movie_id, str(payload.session_id), str(payload.event_id), payload.seconds)
    return {"ok": True}

@app.get("/api/recommendations")
def recommendations(profile: Profile):
    result, affinity = recommend(db.states(str(profile)), db.dwell_totals(str(profile)))
    return {"movies": result, "affinity": affinity, "model": "behavior-content-v1"}

@app.delete("/api/dwell")
def delete_dwell(profile: Profile):
    db.clear_dwell(str(profile))
    return {"ok": True}

@app.delete("/api/profile")
def reset(profile: Profile):
    db.reset(str(profile))
    return {"ok": True}

app.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1] / "web", html=True), name="web")
