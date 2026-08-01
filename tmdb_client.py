"""
Thin wrapper around The Movie Database (TMDB) API v3.

Get a free API key at https://www.themoviedb.org/settings/api — approval is
near-instant for personal/hobby use. This is the enrichment source Letterboxd's
own developer page points people toward, so it's on much firmer ground than
the scraper module.
"""

import requests
from typing import Optional

TMDB_BASE = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w342"


class TMDBClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self._search_cache: dict[str, Optional[dict]] = {}
        self._details_cache: dict[int, dict] = {}

    def _get(self, path: str, **params) -> dict:
        params["api_key"] = self.api_key
        resp = requests.get(f"{TMDB_BASE}{path}", params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()

    def find_movie(self, title: str, year: Optional[int] = None) -> Optional[dict]:
        cache_key = f"{title}|{year}"
        if cache_key in self._search_cache:
            return self._search_cache[cache_key]

        # First, try searching with year for precision
        results = self._get("/search/movie", query=title, year=year or "").get("results", [])

        if not results and year:
            # Loosen search if exact year didn't match
            results = self._get("/search/movie", query=title).get("results", [])

        if not results:
            self._search_cache[cache_key] = None
            return None

        # Prefer results with matching year, then by popularity
        if year:
            year_matches = [
                r for r in results
                if r.get("release_date") and str(year) in r.get("release_date", "")
            ]
            if year_matches:
                match = max(year_matches, key=lambda r: r.get("popularity", 0))
            else:
                match = results[0]
        else:
            match = max(results, key=lambda r: r.get("popularity", 0))

        self._search_cache[cache_key] = match
        return match

    def get_movie_details(self, tmdb_id: int) -> dict:
        if tmdb_id in self._details_cache:
            return self._details_cache[tmdb_id]
        details = self._get(f"/movie/{tmdb_id}", append_to_response="credits,keywords,recommendations")
        self._details_cache[tmdb_id] = details
        return details

    def enrich(self, title: str, year: Optional[int] = None) -> Optional[dict]:
        """One-stop: title/year -> enriched movie dict, or None if TMDB has no match."""
        match = self.find_movie(title, year)
        if not match:
            return None

        details = self.get_movie_details(match["id"])
        crew = details.get("credits", {}).get("crew", [])
        cast = details.get("credits", {}).get("cast", [])

        director = next((c["name"] for c in crew if c.get("job") == "Director"), None)
        recs = [
            {
                "id": r["id"],
                "title": r["title"],
                "year": (r.get("release_date") or "")[:4],
                "poster_url": f"{TMDB_IMAGE_BASE}{r['poster_path']}" if r.get("poster_path") else None,
            }
            for r in details.get("recommendations", {}).get("results", [])[:10]
        ]

        return {
            "tmdb_id": details["id"],
            "genres": [g["name"] for g in details.get("genres", [])],
            "director": director,
            "cast": [c["name"] for c in cast[:5]],
            "keywords": [k["name"] for k in details.get("keywords", {}).get("keywords", [])],
            "runtime": details.get("runtime"),
            "poster_url": f"{TMDB_IMAGE_BASE}{details['poster_path']}" if details.get("poster_path") else None,
            "vote_average": details.get("vote_average"),
            "recommendations": recs,
        }
