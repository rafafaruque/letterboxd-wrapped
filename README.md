# Letterboxd Wrapped — backend

Pulls a public Letterboxd diary, enriches each film via TMDB (+ Letterboxd's
own genre/theme tags), and outputs a single JSON file with:

- **stats**: total films, hours watched, rewatches, average rating, top
  genres/themes/directors/actors, decade breakdown, highest & lowest rated
- **recommendations**: unwatched films ranked by overlap with your top-rated
  films

This is the engine, not the website yet — it's a CLI that writes `wrapped.json`.
The frontend (the animated reveal) reads that file; we haven't built it yet.

## Setup

```bash
pip install -r requirements.txt
```

Get a free TMDB API key: https://www.themoviedb.org/settings/api (choose
"Developer", approval is near-instant for personal projects).

## Usage

```bash
# first run: limit to ~15 films so you can check things work before
# waiting on (or rate-limiting into) a whole diary
python main.py your_username YOUR_TMDB_KEY --limit 15

# full run once that looks right
python main.py your_username YOUR_TMDB_KEY --out wrapped.json
```

Progress prints to the terminal as it goes (this can take a while for a big
diary — it's making one request per unique film to Letterboxd and one to
TMDB, on purpose, with a delay between requests).

## If `get_diary()` comes back empty

This is the single most likely failure point, because I wrote `scraper.py`
without being able to load a live Letterboxd page to confirm the markup.
If it happens:

1. Confirm the profile is public and the username is spelled right —
   `ScrapeError` will fire on a 404.
2. Open `https://letterboxd.com/{username}/films/diary/` in a browser, view
   source, and find one diary row. Compare its actual HTML to what
   `get_diary()` in `scraper.py` is looking for (`tr.diary-entry-row`, a
   `data-film-slug` attribute, a `.rating` element with a `rated-N` class).
3. Update the selector(s) that don't match. The function is written so each
   piece of data (slug, title, year, rating, date, rewatch, liked) is pulled
   independently — if one field is off, the others should still work.

Same idea applies to `get_film_genres_and_themes()` if themes come back empty.

## The ToS thing, briefly

Letterboxd's Terms of Use technically prohibit automated scraping. This is
the option you picked, and it's how most existing Letterboxd side projects
work in practice, but it's worth remembering: keep request volume reasonable,
and don't be surprised if a Letterboxd redesign breaks the selectors above
without warning.

## Next up

The frontend — an animated, story-style reveal that reads `wrapped.json` and
walks through the stats and recommendations one screen at a time.
