"""Interpretable behavior-aware content-based baseline; no trained model yet."""
from collections import defaultdict
from .catalog import MOVIES, BY_ID

def interaction_weight(state, seconds):
    # Explicit ratings override other signals. Labeled comments are a weaker
    # explicit signal. Unlabeled text is not assumed to be positive.
    rating = state.get("rating")
    if rating is not None:
        return {1: -4.0, 2: -2.0, 3: 0.0, 4: 2.0, 5: 4.0}[rating]
    sentiment = state.get("comment_sentiment") if state.get("comment", "").strip() else None
    if sentiment is not None:
        return {"positive": 1.0, "neutral": 0.0, "negative": -1.0}[sentiment]
    interest = 1.5 if state.get("watchlist") else 0.0
    interest += 0.25 if state.get("watched") else 0.0
    interest += min(1.0, max(0, seconds - 10) / 80)
    return interest

def recommend(states, dwell, limit=12):
    affinity = defaultdict(float)
    for movie_id in states.keys() | dwell.keys():
        movie = BY_ID.get(movie_id)
        if not movie:
            continue
        weight = interaction_weight(states.get(movie_id, {}), dwell.get(movie_id, 0))
        for genre in movie["genres"]:
            affinity[genre] += weight / len(movie["genres"])

    candidates = []
    for movie in MOVIES:
        state = states.get(movie["id"], {})
        if state.get("watched") or state.get("rating") is not None:
            continue
        components = {g: affinity[g] for g in movie["genres"]}
        score = sum(components.values()) / len(components)
        positive = [g for g in movie["genres"] if components[g] > 0]
        positive.sort(key=lambda g: (-components[g], g))
        explanation = "Matches your interest in " + " and ".join(positive[:2]) if score > 0 and positive else (
            "Less aligned with your current preferences" if score < 0 else "Explore the demo catalog")
        candidates.append({**movie, "score": round(score, 3), "reason": explanation})
    candidates.sort(key=lambda m: (-m["score"], m["title"]))
    return candidates[:limit], dict(sorted(((k, round(v, 3)) for k,v in affinity.items() if abs(v)>1e-9), key=lambda x: -x[1]))
