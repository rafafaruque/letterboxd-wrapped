"""Rank TMDB recommendations from distinct favorites, with traceable reasons."""
from collections import Counter
import unicodedata

def normalize(title):
    return ' '.join(unicodedata.normalize('NFKC', title).casefold().split())

def recommend_movies(enriched_entries, watched_titles, top_n=10):
    watched = {normalize(t) for t in watched_titles}
    watched_ids = {e.get('tmdb_id') for e in enriched_entries if e.get('tmdb_id')}
    unique = {}
    for e in enriched_entries:
        if e.get('rating') is not None:
            key = e.get('tmdb_id') or (normalize(e['title']), e.get('year'))
            if key not in unique or e['rating'] > unique[key]['rating']:
                unique[key] = e
    rated = sorted(unique.values(), key=lambda e: e['rating'], reverse=True)
    seeds = [e for e in rated if e['rating'] >= 4.5] or rated[:max(1, len(rated)//4)]
    scores, info, sources = Counter(), {}, {}
    for seed in seeds:
        seen = set()
        for rec in seed.get('recommendations') or []:
            key = rec.get('id')
            if not key or key in seen or key in watched_ids or normalize(rec.get('title', '')) in watched:
                continue
            seen.add(key)
            scores[key] += 1
            info[key] = rec
            sources.setdefault(key, []).append(seed['title'])
    return [{**info[key], 'match_count': count,
             'reason': f'TMDB recommends this alongside {", ".join(sources[key][:2])}, which you rated highly.'}
            for key, count in scores.most_common(top_n)]
