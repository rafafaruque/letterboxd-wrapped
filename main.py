"""
Usage:
    python main.py <letterboxd_username> <tmdb_api_key> [--out wrapped.json] [--limit N]

--limit is handy for a first test run -- it caps how many unique films get
enriched via TMDB/Letterboxd so you're not waiting on (or rate-limiting into)
a diary with hundreds of entries while you're still checking selectors work.
"""

import argparse
import json
import sys
from typing import Optional

from scraper import get_diary, get_film_genres_and_themes, ScrapeError
from tmdb_client import TMDBClient
from aggregate import aggregate_stats
from recommend import recommend_movies


def build_wrapped(username: str, tmdb_api_key: str, limit: Optional[int] = None) -> dict:
    print(f"Fetching {username}'s diary...", file=sys.stderr)
    diary = get_diary(username)
    if not diary:
        print(
            "No diary entries found. Either this profile has none, it's not public, "
            "or the diary selectors need updating (see scraper.py's module docstring).",
            file=sys.stderr,
        )
    print(f"Found {len(diary)} diary entries.", file=sys.stderr)

    if limit:
        diary = diary[:limit]
        print(f"--limit set: only enriching the first {limit} entries.", file=sys.stderr)

    client = TMDBClient(tmdb_api_key)
    enriched = []
    watched_titles = {entry.title for entry in diary}
    film_cache: dict[str, dict] = {}  # avoid re-fetching the same film on rewatches

    for i, entry in enumerate(diary, 1):
        if entry.film_slug not in film_cache:
            print(f"  [{i}/{len(diary)}] enriching: {entry.title} ({entry.year})", file=sys.stderr)
            tmdb_data = client.enrich(entry.title, entry.year) or {}
            try:
                lb_data = get_film_genres_and_themes(entry.film_slug)
            except ScrapeError as e:
                print(f"    (couldn't fetch Letterboxd genres/themes: {e})", file=sys.stderr)
                lb_data = {"genres": [], "themes": []}

            merged_film = {**tmdb_data, "themes": lb_data.get("themes", [])}
            if not merged_film.get("genres"):
                merged_film["genres"] = lb_data.get("genres", [])
            film_cache[entry.film_slug] = merged_film

        enriched.append({
            **film_cache[entry.film_slug],
            "title": entry.title,
            "year": entry.year,
            "rating": entry.rating,
            "watched_date": entry.watched_date,
            "rewatch": entry.rewatch,
        })

    stats = aggregate_stats(enriched)
    recommendations = recommend_movies(enriched, watched_titles)

    return {"username": username, "stats": stats, "recommendations": recommendations}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build a Letterboxd Wrapped JSON file.")
    parser.add_argument("username", help="Letterboxd username (must be public)")
    parser.add_argument("tmdb_api_key", help="Your TMDB v3 API key")
    parser.add_argument("--out", default="wrapped.json", help="Output JSON path")
    parser.add_argument("--limit", type=int, default=None, help="Only enrich the first N diary entries (for testing)")
    args = parser.parse_args()

    result = build_wrapped(args.username, args.tmdb_api_key, args.limit)
    with open(args.out, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\nWrote {args.out}", file=sys.stderr)
