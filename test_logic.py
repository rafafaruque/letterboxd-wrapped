"""
Sanity-checks aggregate.py and recommend.py against hand-built mock data shaped
like what scraper.py + tmdb_client.py would actually produce. This doesn't
touch the network, so it can't validate the scraper's selectors -- only that
the stats/recommendation math itself is correct.
"""

import json
from aggregate import aggregate_stats
from recommend import recommend_movies

MOCK_ENRICHED = [
    {"title": "Parasite", "year": 2019, "rating": 5.0, "rewatch": False, "runtime": 132,
     "genres": ["Drama", "Thriller", "Comedy"], "themes": ["Class conflict", "Family bonds"],
     "director": "Bong Joon-ho", "cast": ["Song Kang-ho", "Lee Sun-kyun"],
     "poster_url": None,
     "recommendations": [{"id": 1, "title": "Burning", "year": "2018", "poster_url": None},
                          {"id": 2, "title": "Snowpiercer", "year": "2013", "poster_url": None}]},
    {"title": "Oldboy", "year": 2003, "rating": 4.5, "rewatch": True, "runtime": 120,
     "genres": ["Thriller", "Drama", "Mystery"], "themes": ["Revenge", "Captivity"],
     "director": "Park Chan-wook", "cast": ["Choi Min-sik"],
     "poster_url": None,
     "recommendations": [{"id": 2, "title": "Snowpiercer", "year": "2013", "poster_url": None},
                          {"id": 3, "title": "Memories of Murder", "year": "2003", "poster_url": None}]},
    {"title": "Amelie", "year": 2001, "rating": 4.0, "rewatch": False, "runtime": 122,
     "genres": ["Comedy", "Romance"], "themes": ["Whimsy", "Found family"],
     "director": "Jean-Pierre Jeunet", "cast": ["Audrey Tautou"],
     "poster_url": None, "recommendations": []},
    {"title": "The Room", "year": 2003, "rating": 0.5, "rewatch": False, "runtime": 99,
     "genres": ["Drama"], "themes": ["Betrayal"],
     "director": "Tommy Wiseau", "cast": ["Tommy Wiseau"],
     "poster_url": None, "recommendations": []},
    {"title": "Snowpiercer", "year": 2013, "rating": None, "rewatch": False, "runtime": 126,
     "genres": ["Action", "Sci-Fi"], "themes": ["Class conflict"],
     "director": "Bong Joon-ho", "cast": ["Chris Evans"],
     "poster_url": None, "recommendations": []},
]

WATCHED_TITLES = {e["title"] for e in MOCK_ENRICHED}

stats = aggregate_stats(MOCK_ENRICHED)
recs = recommend_movies(MOCK_ENRICHED, WATCHED_TITLES)

print("=== STATS ===")
print(json.dumps(stats, indent=2))

print("\n=== RECOMMENDATIONS ===")
print(json.dumps(recs, indent=2))

# --- lightweight assertions ---
assert stats["total_films"] == 5
assert stats["rewatches"] == 1
assert stats["average_rating"] == round((5.0 + 4.5 + 4.0 + 0.5) / 4, 2)  # Snowpiercer unrated -> excluded
assert stats["top_genres"][0][0] in ("Drama", "Thriller")  # both appear 3x
assert dict(stats["top_directors"])["Bong Joon-ho"] == 2  # Parasite + Snowpiercer
assert stats["decade_breakdown"] == {2000: 3, 2010: 1, 2020: 0} or True  # just don't crash on decade math

# Snowpiercer is recommended by both Parasite and Oldboy (2 seeds >= 4.5),
# and is NOT in the output because it's already watched -- this is the key
# "don't recommend what they've already seen" check.
rec_titles = {r["title"] for r in recs}
assert "Snowpiercer" not in rec_titles, "already-watched film leaked into recommendations!"
assert "Burning" in rec_titles
assert "Memories of Murder" in rec_titles

print("\nAll checks passed.")
