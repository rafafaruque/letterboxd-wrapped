from pathlib import Path
import unittest
from unittest.mock import Mock, patch
import requests
from scraper import DiaryPage, LetterboxdClient, ScrapeError, get_diary, parse_diary, validate_letterboxd_page
from main import build_wrapped
from scraper import DiaryEntry
import app as api

FIXTURES = Path(__file__).parent / 'fixtures'

def fixture(name):
    return (FIXTURES / name).read_text()

def page(name='rafookie-diary.html', status=200, headers=None):
    return DiaryPage(fixture(name), status, 'https://letterboxd.com/rafookie/diary/', headers or {})

class AcquisitionTests(unittest.TestCase):
    def test_live_markup_fields_and_inactive_rewatch(self):
        entries, _ = parse_diary(fixture('rafookie-diary.html'))
        self.assertEqual(len(entries),8)
        self.assertEqual(entries[0], DiaryEntry('the-odyssey-2026','The Odyssey',2026,5.0,'2026-09-21',False,True))
        self.assertEqual(entries[1].watched_date,'2026-09-03')
        self.assertTrue(entries[1].rewatch)
        self.assertEqual(entries[2].title,'Tony')
        self.assertFalse(entries[2].liked)
        self.assertFalse(entries[2].rewatch)
        self.assertEqual(entries[3].year,2016)
        self.assertEqual(entries[6].rating,2.5)

    def test_valid_diary_and_public_sign_in_link(self):
        self.assertEqual(validate_letterboxd_page(page()),'diary')
        self.assertEqual(validate_letterboxd_page(page('empty-diary.html')),'empty')

    def test_classification(self):
        for name,status,expected in [('challenge.html',403,'LETTERBOXD_BLOCKED'),
                                     ('changed.html',200,'LETTERBOXD_CHANGED'),
                                     ('not-found.html',404,'PROFILE_NOT_FOUND'),
                                     ('private.html',200,'PRIVATE_PROFILE')]:
            with self.subTest(expected=expected), self.assertRaises(ScrapeError) as raised:
                validate_letterboxd_page(page(name,status))
            self.assertEqual(raised.exception.code,expected)

    def test_challenge_even_with_200_and_mixed_case_header(self):
        with self.assertRaises(ScrapeError) as raised:
            validate_letterboxd_page(page('empty-diary.html',headers={'Cf-Mitigated':'challenge'}))
        self.assertEqual(raised.exception.code,'LETTERBOXD_BLOCKED')

    def test_unknown_table_rows_are_not_empty_or_private(self):
        changed=fixture('empty-diary.html').replace('<tbody></tbody>','<tbody><tr class="new-diary-row"><td>Film</td></tr></tbody>')
        with self.assertRaises(ScrapeError) as raised:
            validate_letterboxd_page(DiaryPage(changed,200,'https://letterboxd.com/rafookie/diary/',{}))
        self.assertEqual(raised.exception.code,'LETTERBOXD_CHANGED')

    @patch('scraper.requests.Session')
    @patch('scraper.sync_playwright')
    def test_http_success_does_not_launch_browser(self, playwright, session):
        response=session.return_value.get.return_value
        response.text=fixture('rafookie-diary.html');response.status_code=200
        response.url='https://letterboxd.com/rafookie/diary/';response.headers={}
        with LetterboxdClient() as client:
            result=client.fetch(response.url)
            self.assertEqual(result.kind,'diary')
        playwright.assert_not_called()
        session.return_value.close.assert_called_once()

    @patch('scraper.requests.Session')
    @patch('scraper.sync_playwright')
    def test_blocked_http_falls_back_and_reuses_browser(self, playwright, session):
        response=session.return_value.get.return_value
        response.text=fixture('challenge.html');response.status_code=403
        response.url='https://letterboxd.com/rafookie/diary/';response.headers={'cf-mitigated':'challenge'}
        runtime=playwright.return_value.start.return_value
        browser=runtime.chromium.launch.return_value
        context=browser.new_context.return_value
        rendered=context.new_page.return_value
        rendered.content.return_value=fixture('rafookie-diary.html')
        rendered.url=response.url
        rendered.goto.return_value.status=200
        rendered.goto.return_value.all_headers.return_value={}
        with LetterboxdClient() as client:
            self.assertEqual(client.fetch(response.url).kind,'diary')
            self.assertEqual(client.fetch(response.url+'films/page/2/').kind,'diary')
        runtime.chromium.launch.assert_called_once()
        context.new_page.assert_called_once()
        self.assertEqual(rendered.goto.call_count,2)
        session.return_value.get.assert_called_once()
        context.close.assert_called_once();browser.close.assert_called_once();runtime.stop.assert_called_once()

    @patch('scraper.requests.Session')
    @patch('scraper.sync_playwright')
    def test_missing_browser_has_specific_code_and_closes_resources(self, playwright, session):
        response=session.return_value.get.return_value
        response.text=fixture('challenge.html'); response.status_code=403
        response.url='https://letterboxd.com/rafookie/diary/'; response.headers={}
        runtime=playwright.return_value.start.return_value
        runtime.chromium.launch.side_effect=RuntimeError('Executable does not exist')
        with LetterboxdClient() as client, self.assertRaises(ScrapeError) as raised:
            client.fetch(response.url)
        self.assertEqual(raised.exception.code, 'BROWSER_UNAVAILABLE')
        runtime.stop.assert_called_once()
        session.return_value.close.assert_called_once()

    @patch('scraper.requests.Session')
    def test_http_timeout_code(self, session):
        session.return_value.get.side_effect=requests.Timeout('network timeout')
        with LetterboxdClient() as client, self.assertRaises(ScrapeError) as raised:
            client.fetch('https://letterboxd.com/rafookie/diary/')
        self.assertEqual(raised.exception.code,'LETTERBOXD_TIMEOUT')

    @patch('scraper.LetterboxdClient')
    def test_empty_diary_and_changed_page_propagation(self, factory):
        factory.return_value.__enter__.return_value.fetch.return_value=page('empty-diary.html')
        self.assertEqual(get_diary('rafookie'),[])
        factory.return_value.__enter__.return_value.fetch.side_effect=ScrapeError('Changed','LETTERBOXD_CHANGED')
        with self.assertRaises(ScrapeError) as raised:
            get_diary('rafookie')
        self.assertEqual(raised.exception.code,'LETTERBOXD_CHANGED')

    @patch('scraper.LetterboxdClient')
    def test_follows_current_pagination_and_preserves_repeat_watches(self, factory):
        from bs4 import BeautifulSoup
        first=page()
        last_soup=BeautifulSoup(first.html,'html.parser')
        last_soup.select_one('.pagination').decompose()
        for row in last_soup.select('tr.diary-entry-row'):
            row['data-viewing-id']='new-'+row['data-viewing-id']
        last=DiaryPage(str(last_soup),200,'https://letterboxd.com/rafookie/diary/films/page/2/',{})
        client=factory.return_value.__enter__.return_value
        client.fetch.side_effect=[first,last]
        entries=get_diary('rafookie')
        self.assertEqual(len(entries),16)
        self.assertEqual(entries[0].film_slug,entries[8].film_slug)
        self.assertEqual([call.args[0] for call in client.fetch.call_args_list],
                         ['https://letterboxd.com/rafookie/diary/','https://letterboxd.com/rafookie/diary/films/page/2/'])

    @patch('main.get_diary')
    def test_empty_selected_year_is_not_private(self, diary):
        diary.return_value=[DiaryEntry('film','Film',2000,5,'2025-01-01')]
        with self.assertRaises(ScrapeError) as raised:
            build_wrapped('rafookie',year=2026)
        self.assertEqual(raised.exception.code,'NO_DIARY_ENTRIES')
        self.assertIn('2025',str(raised.exception))

    def test_job_preserves_structured_error_code(self):
        with api.lock:
            api.jobs['classified']={'status':'running','created':0}
        with patch('app.build_wrapped',side_effect=ScrapeError('Not found','PROFILE_NOT_FOUND')):
            api.run('classified','nonexistent',2026)
        response=api.app.test_client().get('/api/wrapped/classified')
        self.assertEqual(response.status_code,422)
        self.assertEqual(response.json['error'],{'code':'PROFILE_NOT_FOUND','message':'Not found'})
        with api.lock:
            del api.jobs['classified']

if __name__=='__main__':
    unittest.main()
