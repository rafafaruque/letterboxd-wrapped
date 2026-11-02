# Diary fixtures

`rafookie-diary.html` contains the first eight actual diary rows and pagination from the public `https://letterboxd.com/rafookie/diary/` response captured during this repair (HTTP 200; 50 rows on the full page). It retains actual title, watch-date, release-year, rating, like and rewatch markup. Remote scripts, challenge tokens and unrelated site navigation were removed.

`not-found.html` retains the title/text of the actual 404 response for `lbwrapped-nonexistent-8f3c2917`.

`challenge.html` is a minimal reproduction of the actual legacy-route Cloudflare response, with volatile tokens removed. `empty-diary.html`, `private.html` and `changed.html` are deliberately constructed boundary fixtures; they are not claimed to be captures of those profile states. Empty uses the observed diary shell and an explicit empty message. Changed preserves the shell but changes the entry structure.

These fixtures are offline and contain no credentials or browser cookies. Normal CI never hits Letterboxd. `tests/live_smoke.py` is opt-in.
