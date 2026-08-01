"""
Turns a list of enriched diary entries into the stats block that powers the
Wrapped-style reveal: top genres, top themes, top directors/actors, decade
breakdown, hours watched, rating distribution, etc.
"""

from collections import Counter
from typing import Any


def aggregate_stats(enriched_entries: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Each item in enriched_entries is expected to look like:
    {
        "title": str, "year": int | None, "rating": float | None,
        "watched_date": str | None, "rewatch": bool,
        "genres": [str], "themes": [str], "director": str | None,
        "cast": [str], "runtime": int | None, "poster_url": str | None,
    }
    """
    genre_counter: Counter[str] = Counter()
    theme_counter: Counter[str] = Counter()
    director_counter: Counter[str] = Counter()
    actor_counter: Counter[str] = Counter()
    decade_counter: Counter[int] = Counter()
    ratings: list[float] = []
    total_runtime_minutes = 0
    rewatches = 0

    for entry in enriched_entries:
        genre_counter.update(entry.get("genres") or [])
        theme_counter.update(entry.get("themes") or [])
        if entry.get("director"):
            director_counter[entry["director"]] += 1
        actor_counter.update(entry.get("cast") or [])
        if entry.get("year"):
            decade_counter[(entry["year"] // 10) * 10] += 1
        if entry.get("rating") is not None:
            ratings.append(entry["rating"])
        total_runtime_minutes += entry.get("runtime") or 0
        if entry.get("rewatch"):
            rewatches += 1

    rated_entries = [e for e in enriched_entries if e.get("rating") is not None]
    highest_rated = sorted(rated_entries, key=lambda e: e["rating"], reverse=True)[:5]
    lowest_rated = sorted(rated_entries, key=lambda e: e["rating"])[:5]

    return {
        "total_films": len(enriched_entries),
        "total_hours": round(total_runtime_minutes / 60, 1),
        "rewatches": rewatches,
        "average_rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
        "top_genres": genre_counter.most_common(10),
        "top_themes": theme_counter.most_common(10),
        "top_directors": director_counter.most_common(5),
        "top_actors": actor_counter.most_common(5),
        "decade_breakdown": dict(sorted(decade_counter.items())),
        "highest_rated": [
            {"title": e["title"], "year": e.get("year"), "rating": e["rating"], "poster_url": e.get("poster_url")}
            for e in highest_rated
        ],
        "lowest_rated": [
            {"title": e["title"], "year": e.get("year"), "rating": e["rating"], "poster_url": e.get("poster_url")}
            for e in lowest_rated
        ],
    }
