"""Opt-in live pipeline verification. Not discovered by the offline unittest suite."""
import argparse
import json
import logging
import os
import time
from dataclasses import asdict
from pathlib import Path
from dotenv import load_dotenv
from main import build_wrapped
from scraper import get_diary

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--username', default='rafookie')
    parser.add_argument('--year', type=int, default=2026)
    parser.add_argument('--diary-only', action='store_true')
    args = parser.parse_args()
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(name)s %(message)s')
    started = time.monotonic()
    if args.diary_only:
        entries = get_diary(args.username)
        assert entries, 'Live diary was empty'
        print('entries:', len(entries))
        for entry in entries[:8]:
            print(json.dumps(asdict(entry), ensure_ascii=False))
    else:
        result = build_wrapped(args.username, os.getenv('TMDB_API_KEY'), year=args.year,
                               progress=lambda **values: print('progress:', {k:v for k,v in values.items() if k!='preview'}))
        assert result['stats']['total_films'] > 0
        assert result['year'] == args.year
        directory = Path('artifacts'); directory.mkdir(exist_ok=True)
        (directory / 'live-wrapped.json').write_text(json.dumps(result, indent=2))
        print('diary_entries:', result['diary_entries'], 'selected_watches:', result['stats']['total_films'],
              'matched:', result['enrichment']['matched'], 'warnings:', result['warnings'])
    print(f'elapsed_seconds: {time.monotonic()-started:.2f}')
