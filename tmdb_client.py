"""
Thin wrapper around The Movie Database (TMDB) API v3.

Get a free API key at https://www.themoviedb.org/settings/api — approval is
near-instant for personal/hobby use. This is the enrichment source Letterboxd's
own developer page points people toward, so it's on much firmer ground than
the scraper module.
"""

import requests
from errors import WrappedError
import json
import os
import sqlite3
import threading
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from typing import Optional

TMDB_BASE = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w342"


class TMDBClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self._local = threading.local()
        self._lock = threading.Lock()
        self._sessions = []
        path = os.getenv("TMDB_CACHE_PATH", ".cache/tmdb.sqlite3")
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, value TEXT, created REAL)")
        self._search_cache = {}
        self._details_cache = {}

    def close(self):
        for session in self._sessions:
            session.close()
        self._db.close()

    def _get(self, path: str, **params) -> dict:
        cache_key = path + json.dumps(params, sort_keys=True)
        with self._lock:
            row = self._db.execute("SELECT value, created FROM cache WHERE key=?", (cache_key,)).fetchone()
        if row and time.time() - row[1] < 30 * 86400:
            return json.loads(row[0])
        if not hasattr(self._local, "session"):
            session = requests.Session()
            retry = Retry(total=2, backoff_factor=0.5, status_forcelist=[429, 500, 502, 503, 504],
                          allowed_methods=["GET"], respect_retry_after_header=False, raise_on_status=False)
            session.mount("https://", HTTPAdapter(max_retries=retry))
            self._local.session = session
            with self._lock:
                self._sessions.append(session)
        response = self._local.session.get(f"{TMDB_BASE}{path}", params={**params, "api_key": self.api_key}, timeout=(5, 15))
        if response.status_code == 429:
            # Bound the server's requested delay so a job cannot hang indefinitely.
            try:
                delay = min(5, max(0, float(response.headers.get("Retry-After", 1))))
            except ValueError:
                delay = 1
            time.sleep(delay)
            response = self._local.session.get(f"{TMDB_BASE}{path}", params={**params, "api_key": self.api_key}, timeout=(5, 15))
        if not response.ok:
            # Never log requests exceptions: their URLs contain the API key.
            raise WrappedError(f"TMDB returned status {response.status_code}", "TMDB_ERROR")
        value = response.json()
        with self._lock:
            self._db.execute("INSERT OR REPLACE INTO cache VALUES (?, ?, ?)", (cache_key, json.dumps(value), time.time()))
            self._db.commit()
        return value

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
                if r.get("release_date") and str(year) == r.get("release_date", "")[:4]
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
        crew = ((details.get("credits") or {}).get("crew") or [])
        cast = ((details.get("credits") or {}).get("cast") or [])

        director = next((c["name"] for c in crew if c.get("job") == "Director"), None)
        recs = [
            {
                "id": r["id"],
                "title": r["title"],
                "year": (r.get("release_date") or "")[:4],
                "poster_url": f"{TMDB_IMAGE_BASE}{r['poster_path']}" if r.get("poster_path") else None,
            }
            for r in ((details.get("recommendations") or {}).get("results") or [])[:10]
        ]

        return {
            "tmdb_id": details["id"],
            "release_year": int(details["release_date"][:4]) if details.get("release_date") else None,
            "genres": [g["name"] for g in (details.get("genres") or [])],
            "director": director,
            "cast": [c["name"] for c in cast[:5]],
            "keywords": [k["name"] for k in ((details.get("keywords") or {}).get("keywords") or [])],
            "runtime": details.get("runtime"),
            "poster_url": f"{TMDB_IMAGE_BASE}{details['poster_path']}" if details.get("poster_path") else None,
            "vote_average": details.get("vote_average"),
            "recommendations": recs,
        }
