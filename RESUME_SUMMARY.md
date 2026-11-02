# Letterboxd Wrapped V2 — engineering summary

Built a year-scoped editorial film annual using React, Vite, Framer Motion, Flask, Playwright, SQLite and TMDB.

Replaced per-page/per-film Chromium launches and serial enrichment with a reused diary browser, four bounded enrichment workers, reusable HTTP sessions and a persistent metadata cache. Added background job polling with actual stage progress, early diary statistics, partial-result handling and friendly errors.

Designed an accessible warm-paper film annual with contact sheets, rankings, rating distribution, release timeline, sourced keywords, deterministic recommendation reasons and a copyable summary. Added regression tests for data semantics, API jobs and browser states at three viewport sizes.

The pipeline repair added validated HTTP-first acquisition on the canonical diary route, a reusable browser fallback, current-markup fixture tests and structured error classification. Live end-to-end verification for rafookie retrieved 190 diary entries and rendered a year-scoped annual through the API and frontend. The recorded 2026 pipeline run took 3.20 seconds; no general timing or scraping-reliability guarantee is made.
