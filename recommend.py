"""
Generates movie recommendations by looking at the user's highest-rated films,
pulling TMDB's per-film recommendations for each of those "seeds", and ranking
candidates by how often they show up across those seeds -- filtered to
exclude anything already in the diary.
"""

from collections import Counter
from typing import Any


def recommend_movies(
    enriched_entries: list[dict[str, Any]],
    watched_titles: set[str],
    top_n: int = 10,
) -> list[dict[str, Any]]:
    rated = [e for e in enriched_entries if e.get("rating") is not None]

    # Seed from 4.5-5 star films; if nobody scored that high, fall back to
    # the user's top quartile so the function still returns something.
    seeds = [e for e in rated if e["rating"] >= 4.5]
    if not seeds and rated:
        by_rating = sorted(rated, key=lambda e: e["rating"], reverse=True)
        seeds = by_rating[: max(1, len(by_rating) // 4)]

    scores: Counter[tuple[int, str]] = Counter()
    info: dict[tuple[int, str], dict] = {}

    for seed in seeds:
        for rec in seed.get("recommendations") or []:
            if rec["title"] in watched_titles:
                continue
            key = (rec["id"], rec["title"])
            scores[key] += 1
            info[key] = rec

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    return [{**info[key], "match_count": count} for key, count in ranked[:top_n]]
