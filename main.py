"""Diary → year-scoped basic annual → bounded optional enrichment → recommendations."""
import argparse
import json
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from datetime import datetime
from scraper import get_diary, ScrapeError
from errors import error_payload
from tmdb_client import TMDBClient
from aggregate import aggregate_stats
from recommend import recommend_movies

log = logging.getLogger(__name__)

def build_wrapped(username, tmdb_api_key=None, limit=None, year=None, progress=None):
    report = progress or (lambda **kwargs: None)
    report(stage='reading your diary', progress=None, message='Opening your public diary')
    diary = get_diary(username, progress=report)
    years = sorted({int(e.watched_date[:4]) for e in diary if e.watched_date}, reverse=True)
    year = year or (years[0] if years else datetime.now().year)
    selected = [e for e in diary if e.watched_date and int(e.watched_date[:4]) == year]
    if not selected:
        raise ScrapeError(f'No diary entries found for {year}. ' + (f'Available years: {", ".join(map(str, years))}.' if years else 'Log films in your public Letterboxd diary to create an annual.'), 'NO_DIARY_ENTRIES')
    tmdb_errors = []
    log.info("wrapped_year_scope username=%s diary_entries=%s selected_year=%s selected_entries=%s available_years=%s", username, len(diary), year, len(selected), years)
    def result(entries, warnings, matched=0):
        return dict(username=username, year=year, available_years=years, stats=aggregate_stats(entries),
                    recommendations=recommend_movies(entries, {e.title for e in diary}), warnings=warnings,
                    enrichment=dict(matched=matched, total=len(unique), errors=tmdb_errors), diary_entries=len(diary))
    unique = {e.film_slug: e for e in selected}
    basic = [asdict(e) for e in selected]
    report(stage='matching films', progress=10, completed=0, total=len(unique), preview=result(basic, ['Film details are still developing.']))
    cache = {}
    failures = 0
    client = None
    if tmdb_api_key:
        try:
            client = TMDBClient(tmdb_api_key)
        except Exception as exc:
            tmdb_errors.append(error_payload("TMDB_ERROR", "TMDB enrichment could not initialize."))
            log.warning('TMDB enrichment could not initialize; using diary-only data')
    targets = list(unique.values())[:limit] if limit else list(unique.values())
    try:
        if client:
            with ThreadPoolExecutor(max_workers=4) as pool:
                futures = {pool.submit(client.enrich, e.title, e.year): e for e in targets}
                for index, future in enumerate(as_completed(futures), 1):
                    entry = futures[future]
                    try:
                        data = future.result()
                        if data:
                            cache[entry.film_slug] = data
                        else:
                            failures += 1
                    except Exception as exc:
                        failures += 1
                        tmdb_errors.append(error_payload('TMDB_ERROR', f'Film details unavailable for {entry.title}.'))
                        log.warning('tmdb_enrichment_failure title=%r code=TMDB_ERROR exception_type=%s', entry.title, type(exc).__name__)
                    report(stage='matching films', progress=10 + round(80 * index / len(targets)), completed=index,
                           total=len(targets), message=entry.title)
    finally:
        if client:
            client.close()
    enriched = [{**cache.get(e.film_slug, {}), **asdict(e)} for e in selected]
    warnings = []
    if not client:
        warnings.append('TMDB enrichment is unavailable. Diary statistics are available; film details and recommendations are unavailable.')
    elif failures or len(cache) < len(unique):
        warnings.append(f'Film details available for {len(cache)} of {len(unique)} unique films. Hours and film breakdowns cover matched data only.')
    report(stage='assembling your cut', progress=95, message='Calculating your annual')
    return result(enriched, warnings, len(cache))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Build a film annual')
    parser.add_argument('username')
    parser.add_argument('tmdb_api_key', nargs='?')
    parser.add_argument('--year', type=int)
    parser.add_argument('--limit', type=int, help='Cap enriched unique films, preserving diary statistics')
    parser.add_argument('--out', default='wrapped.json')
    args = parser.parse_args()
    with open(args.out, 'w') as file:
        json.dump(build_wrapped(args.username, args.tmdb_api_key, args.limit, args.year), file, indent=2)
