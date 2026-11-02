import os
import tempfile
import time
import unittest
from unittest.mock import patch
from aggregate import aggregate_stats
from recommend import recommend_movies
from scraper import DiaryEntry, ScrapeError, parse_diary
from main import build_wrapped
from tmdb_client import TMDBClient
import app as api

class BackendTests(unittest.TestCase):
    def test_duplicate_watches_and_missing_data(self):
        rows = [dict(title='Film', film_slug='film', watched_date='2026-01-01', rating=5, runtime=120, year=2000),
                dict(title='Film', film_slug='film', watched_date='2026-02-01', rating=3, runtime=120, rewatch=True, year=2000),
                dict(title='Unknown', rating=None)]
        s = aggregate_stats(rows)
        self.assertEqual((s['total_films'], s['unique_films'], s['rewatches']), (3, 2, 1))
        self.assertEqual(s['total_hours'], 4)
        self.assertEqual(s['runtime_coverage'], 2)
        self.assertEqual(s['average_rating'], 4)
        self.assertEqual(len(s['highest_rated']), 1)
        self.assertEqual(s['highest_rated'][0]['rating'], 3)
        self.assertEqual(s['rating_distribution']['5.0'], 1)
        self.assertEqual(s['decade_breakdown'], {2000: 2})
        self.assertEqual(s['top_genres'], [])

    def test_recommendations_unique_seeds_and_watched_ids(self):
        seed = dict(title='Favorite', tmdb_id=10, rating=5, recommendations=[
            dict(id=11, title=' SEEN '), dict(id=12, title='Translated watched film'), dict(id=13, title='New'), dict(id=13, title='New')])
        recs = recommend_movies([seed, seed, dict(title='Seen by ID', tmdb_id=12)], {'seen'})
        self.assertEqual([r['id'] for r in recs], [13])
        self.assertEqual(recs[0]['match_count'], 1)
        self.assertIn('Favorite', recs[0]['reason'])

    def test_diary_parser(self):
        html = '''<table class="diary-table"><tr class="diary-entry-row"><td class="td-film-details"><div data-film-slug="perfect-days" data-item-name="Perfect Days (2023)"></div><h3><a href="/film/perfect-days/">Perfect Days</a></h3></td><td class="td-released"><span>2023</span></td><td><a href="/rafa/films/diary/for/2026/1/2/">2</a><span class="rating rated-9"></span><i class="icon-rewatch"></i></td></tr></table>'''
        rows, _ = parse_diary(html)
        self.assertEqual((rows[0].title, rows[0].year, rows[0].rating, rows[0].watched_date, rows[0].rewatch), ('Perfect Days', 2023, 4.5, '2026-01-02', True))
        with self.assertRaises(ScrapeError):
            parse_diary('<tr class="diary-entry-row"><div data-item-slug="film"></div></tr>')

    @patch('main.get_diary')
    @patch('main.TMDBClient')
    def test_year_scope_failed_enrichment_and_limit(self, client, diary):
        diary.return_value = [DiaryEntry('a','A',2000,5,'2026-01-01'), DiaryEntry('a','A',2000,4,'2026-02-01',True), DiaryEntry('b','B',2001,None,'2026-01-02'), DiaryEntry('old','Old',1990,5,'2025-01-01')]
        client.return_value.enrich.side_effect = RuntimeError('network')
        updates = []
        result = build_wrapped('rafa','key',year=2026,limit=1,progress=lambda **kw: updates.append(kw))
        self.assertEqual(result['stats']['total_films'], 3)
        self.assertEqual(result['available_years'], [2026, 2025])
        self.assertTrue(result['warnings'])
        self.assertEqual(result['enrichment']['errors'][0]['code'], 'TMDB_ERROR')
        self.assertEqual(client.return_value.enrich.call_count, 1)
        self.assertEqual(updates[1]['preview']['stats']['total_films'], 3)
        with self.assertRaises(ScrapeError):
            build_wrapped('rafa',year=2024)

    @patch('main.get_diary', return_value=[DiaryEntry('a','A',2000,None,'2026-01-01')])
    def test_without_tmdb(self, diary):
        result = build_wrapped('rafa',year=2026)
        self.assertEqual(result['stats']['total_films'], 1)
        self.assertEqual(result['recommendations'], [])
        self.assertTrue(result['warnings'])

    def test_persistent_cache(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, TMDB_CACHE_PATH=directory+'/cache.sqlite3'):
            first = TMDBClient('secret')
            with patch('requests.Session') as session:
                session.return_value.get.return_value.ok = True
                session.return_value.get.return_value.json.return_value = {'results': []}
                self.assertIsNone(first.find_movie('Absent',2000))
                self.assertEqual(session.return_value.get.call_count, 2)
            first.close()
            second = TMDBClient('secret')
            with patch('requests.Session') as session:
                self.assertIsNone(second.find_movie('Absent',2000))
                session.assert_not_called()
            second.close()

    def test_tmdb_rate_limit_backoff_is_bounded(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, TMDB_CACHE_PATH=directory+'/cache.sqlite3'):
            client = TMDBClient('secret')
            with patch('requests.Session') as session, patch('tmdb_client.time.sleep') as sleep:
                from unittest.mock import Mock
                limited = Mock(status_code=429, headers={'Retry-After':'900'})
                ready = Mock(status_code=200, ok=True)
                ready.json.return_value = {'results':[]}
                session.return_value.get.side_effect = [limited, ready]
                client._get('/search/movie', query='Film')
                sleep.assert_called_once_with(5)
                self.assertEqual(session.return_value.get.call_count,2)
                for call in session.return_value.get.call_args_list:
                    self.assertEqual(call.kwargs['timeout'],(5,15))
            client.close()

    def test_missing_tmdb_credits_and_poster_keep_other_details(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, TMDB_CACHE_PATH=directory+'/cache.sqlite3'):
            client=TMDBClient('secret')
            with patch.object(client, 'find_movie', return_value={'id': 1}), patch.object(client, 'get_movie_details', return_value={'id':1,'runtime':100,'credits':None,'poster_path':None,'genres':None,'keywords':None,'recommendations':None}):
                enriched=client.enrich('A film',2000)
                self.assertEqual(enriched['runtime'],100)
                self.assertIsNone(enriched['poster_url'])
                self.assertIsNone(enriched['director'])
                self.assertEqual(enriched['cast'],[])
                self.assertEqual(enriched['genres'],[])
            client.close()

    def test_tmdb_error_has_tmdb_code(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, TMDB_CACHE_PATH=directory+'/cache.sqlite3'):
            client=TMDBClient('secret')
            with patch('requests.Session') as session:
                session.return_value.get.return_value.status_code=401
                session.return_value.get.return_value.ok=False
                from errors import WrappedError
                with self.assertRaises(WrappedError) as raised:
                    client._get('/search/movie',query='Film')
                self.assertEqual(raised.exception.code,'TMDB_ERROR')
            client.close()

    def test_api_validation_and_job_contract(self):
        client = api.app.test_client()
        for body in ({'username':'../x'}, {'username':'rafa','year':'2026'}, [], {'username':'rafa','year':True}):
            self.assertEqual(client.post('/api/wrapped',json=body).status_code,400)
        with patch('app.pool.submit'):
            response = client.post('/api/wrapped',json={'username':'rafa','year':2026})
        self.assertEqual(response.status_code,202)
        job_id = response.json['job_id']
        self.assertEqual(client.get(f'/api/wrapped/{job_id}').status_code,202)
        self.assertEqual(client.get(f'/api/wrapped/{job_id}/status').json['stage'],'reading your diary')
        with patch('app.build_wrapped', return_value={'username':'rafa','year':2026,'stats':{}}):
            api.run(job_id,'rafa',2026)
        self.assertEqual(client.get(f'/api/wrapped/{job_id}/status').json['status'],'complete')
        self.assertEqual(client.get(f'/api/wrapped/{job_id}').json['username'],'rafa')
        self.assertEqual(client.get('/api/wrapped/missing/status').status_code,404)
        with api.lock:
            api.jobs.clear()

    def test_friendly_errors(self):
        with api.lock:
            api.jobs['test'] = {'status':'running','created':time.time()}
        with patch('app.build_wrapped',side_effect=ValueError('SECRET')):
            api.run('test','rafa',2026)
        response = api.app.test_client().get('/api/wrapped/test/status')
        self.assertNotIn('SECRET', str(response.json))
        self.assertEqual(response.json['status'],'error')
        with api.lock:
            api.jobs.clear()

if __name__ == '__main__':
    unittest.main()
