"""Validated public diary acquisition: HTTP first, one reusable browser if needed."""
import logging
import re
from dataclasses import dataclass
from datetime import date
from typing import Optional
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from errors import ScrapeError

BASE_URL = 'https://letterboxd.com'
USER_AGENT = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
              'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36')
log = logging.getLogger(__name__)


@dataclass
class DiaryEntry:
    film_slug: str
    title: str
    year: Optional[int]
    rating: Optional[float]
    watched_date: Optional[str]
    rewatch: bool = False
    liked: bool = False


@dataclass
class DiaryPage:
    html: str
    status: int
    url: str
    headers: dict
    source: str = 'http'
    kind: Optional[str] = None


def _safe_url(url):
    parsed = urlsplit(url)
    return f'{parsed.scheme}://{parsed.netloc}{parsed.path}'


def _challenge(soup, headers):
    title = soup.title.get_text(strip=True).lower() if soup.title else ''
    return ({key.lower(): value for key, value in headers.items()}.get('cf-mitigated', '').lower() == 'challenge'
            or bool(soup.select_one('#challenge-running, #challenge-form, #cf-challenge-running'))
            or (title in ('just a moment...', 'attention required! | cloudflare')
                and ('cloudflare' in str(soup).lower() or 'enable javascript and cookies' in soup.get_text().lower())))


def validate_letterboxd_page(page):
    """Return diary/empty only for a recognizable public diary; otherwise raise a typed error."""
    soup = BeautifulSoup(page.html, 'html.parser')
    title = soup.title.get_text(strip=True) if soup.title else ''
    rows = soup.select('tr.diary-entry-row')
    challenge = _challenge(soup, page.headers)
    log.info('letterboxd_page source=%s status=%s final_url=%s title=%r html_length=%s diary_rows=%s challenge=%s',
             page.source, page.status, _safe_url(page.url), title, len(page.html), len(rows), challenge)
    if challenge:
        raise ScrapeError('Letterboxd returned an access challenge. Please try again later.', 'LETTERBOXD_BLOCKED')
    if page.status == 404:
        raise ScrapeError('That Letterboxd profile could not be found. Check the username.', 'PROFILE_NOT_FOUND')
    body_classes = soup.body.get('class', []) if soup.body else []
    message = soup.select_one('main, #content, .message, .error-message')
    text = (message or soup).get_text(' ', strip=True).lower()
    # Ordinary navigation includes a Sign in link even on public pages; that is not a gate.
    private_message = soup.select_one('.message, .error-message, .private-profile-message')
    private_text = private_message.get_text(' ', strip=True).lower() if private_message else ''
    private_notice = not rows and (
        any(phrase in private_text for phrase in ('profile is private', 'diary is private', 'diary is only visible'))
        or ('private' in title.lower() and any(phrase in text for phrase in ('profile is private', 'diary is private')))
    )
    login_gate = '/sign-in' in urlsplit(page.url).path and bool(soup.select_one('form input[type="password"]'))
    if private_notice or login_gate:
        raise ScrapeError('This diary requires access to a private profile. A public diary is needed.', 'PRIVATE_PROFILE')
    if page.status in (401, 403, 429):
        raise ScrapeError('Letterboxd denied this request. This does not mean the profile is private.', 'LETTERBOXD_BLOCKED')
    if page.status >= 400:
        raise ScrapeError('Letterboxd is temporarily unavailable. Please retry later.', 'LETTERBOXD_UNAVAILABLE')
    is_diary = ('films-diary' in body_classes or 'diary' in body_classes) and 'diary' in title.lower() and 'letterboxd' in title.lower()
    table = soup.select_one('#diary-table, table.diary-table')
    if is_diary and rows and table:
        page.kind = 'diary'
        return page.kind
    empty_notice = any(phrase in text for phrase in ('no diary entries', 'has not logged', 'hasn’t logged', "hasn't logged", 'no films logged'))
    # A changed entry row must not turn a populated table into an empty diary.
    has_unrecognized_items = table and (table.select_one('tbody tr') or table.select_one('[data-item-slug], [data-film-slug]'))
    if is_diary and not rows and not has_unrecognized_items and (table or empty_notice):
        page.kind = 'empty'
        return page.kind
    raise ScrapeError('We couldn’t read this public diary right now. Letterboxd’s page format may have changed.', 'LETTERBOXD_CHANGED')


class LetterboxdClient:
    """Own the HTTP session and lazily allocate at most one Playwright context."""
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': USER_AGENT,
                                     'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                                     'Accept-Language': 'en-US,en;q=0.9'})
        retry = Retry(total=2, backoff_factor=0.5, status_forcelist=[500, 502, 503, 504],
                      allowed_methods=['GET'], respect_retry_after_header=False)
        self.session.mount('https://', HTTPAdapter(max_retries=retry))
        self.playwright = self.browser = self.context = self.page = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        try:
            if self.context:
                self.context.close()
        finally:
            try:
                if self.browser:
                    self.browser.close()
            finally:
                try:
                    if self.playwright:
                        self.playwright.stop()
                finally:
                    self.session.close()

    def _browser_page(self, url):
        if self.page is None:
            try:
                self.playwright = sync_playwright().start()
                self.browser = self.playwright.chromium.launch()
                self.context = self.browser.new_context(user_agent=USER_AGENT)
                self.page = self.context.new_page()
                self.page.route('**/*', lambda route: route.abort() if route.request.resource_type in ('image', 'font', 'media') else route.continue_())
            except Exception as exc:
                log.error('letterboxd_browser_unavailable exception_type=%s; install Chromium with the same Python interpreter used for app.py: python3 -m playwright install chromium', type(exc).__name__)
                raise ScrapeError('Letterboxd requires a browser fallback, but Chromium could not start on the server.', 'BROWSER_UNAVAILABLE') from exc
        try:
            response = self.page.goto(url, wait_until='domcontentloaded', timeout=30000)
            current = DiaryPage(self.page.content(), response.status if response else 200,
                                self.page.url, response.all_headers() if response else {}, 'playwright')
            try:
                validate_letterboxd_page(current)
                return current
            except ScrapeError as exc:
                if exc.code != 'LETTERBOXD_BLOCKED' or not _challenge(BeautifulSoup(current.html, 'html.parser'), current.headers):
                    raise
            # Wait for a real diary or explicit site error, rather than assuming a delay solved a challenge.
            self.page.wait_for_function('''() => !document.querySelector('#challenge-running, #challenge-form, #cf-challenge-running')
                && !/just a moment|attention required/i.test(document.title)
                && (/diary|not found/i.test(document.title) || document.querySelector('form input[type="password"]'))''', timeout=15000)
            return DiaryPage(self.page.content(), 200, self.page.url, {}, 'playwright')
        except PlaywrightTimeout as exc:
            html = self.page.content()
            challenged = _challenge(BeautifulSoup(html, 'html.parser'), {})
            code = 'LETTERBOXD_BLOCKED' if challenged else 'LETTERBOXD_TIMEOUT'
            log.warning('letterboxd_browser_failure code=%s exception_type=%s url=%s', code, type(exc).__name__, _safe_url(url))
            message = 'Letterboxd’s access challenge did not resolve. Please try again later.' if challenged else 'Letterboxd took too long to respond. Please retry.'
            raise ScrapeError(message, code) from exc
        except ScrapeError:
            raise
        except Exception as exc:
            log.warning('letterboxd_browser_failure exception_type=%s url=%s', type(exc).__name__, _safe_url(url))
            raise ScrapeError('The connection to Letterboxd failed. Please retry.', 'LETTERBOXD_UNAVAILABLE') from exc

    def fetch(self, url):
        log.info('letterboxd_fetch requested_url=%s', _safe_url(url))
        if self.page is not None:
            page = self._browser_page(url)
            if page.kind is None:
                validate_letterboxd_page(page)
            return page
        try:
            response = self.session.get(url, timeout=(5, 20))
            page = DiaryPage(response.text, response.status_code, response.url, dict(response.headers))
        except requests.Timeout as exc:
            raise ScrapeError('Letterboxd took too long to respond. Please retry.', 'LETTERBOXD_TIMEOUT') from exc
        except requests.RequestException as exc:
            log.warning('letterboxd_http_failure exception_type=%s url=%s', type(exc).__name__, _safe_url(url))
            raise ScrapeError('The connection to Letterboxd failed. Please retry.', 'LETTERBOXD_UNAVAILABLE') from exc
        try:
            if page.kind is None:
                validate_letterboxd_page(page)
            return page
        except ScrapeError as exc:
            if exc.code != 'LETTERBOXD_BLOCKED':
                raise
            log.info('letterboxd_browser_fallback requested_url=%s', _safe_url(url))
            page = self._browser_page(url)
            if page.kind is None:
                validate_letterboxd_page(page)
            return page


def _rating_from_classes(classes):
    for value in classes:
        match = re.search(r'rated-(?:\D*-)?(\d+)$', value)
        if match and 1 <= int(match[1]) <= 10:
            return int(match[1]) / 2
    return None


def parse_diary(content):
    """Current diary markup, plus tested pre-V2 title/year/date fallbacks."""
    soup = BeautifulSoup(content, 'html.parser')
    entries = []
    for row in soup.select('tr.diary-entry-row'):
        poster = row.select_one('[data-item-slug], [data-film-slug]')
        title_el = row.select_one('.primaryname a, .td-film-details h3 a')
        slug = (poster.get('data-item-slug') or poster.get('data-film-slug')) if poster else None
        if not slug and title_el:
            match = re.search(r'/film/([^/]+)/', title_el.get('href', ''))
            slug = match[1] if match else None
        item_name = (poster.get('data-item-name') or '') if poster else ''
        title = title_el.get_text(strip=True) if title_el else re.sub(r'\s*\(\d{4}\)$', '', item_name)
        if not slug or not title:
            raise ScrapeError('Letterboxd’s film titles could not be read reliably.', 'LETTERBOXD_CHANGED')
        year_el = row.select_one('.col-releaseyear span, .td-released span, .td-released')
        release = re.search(r'\d{4}', year_el.get_text() if year_el else '')
        if not release:
            release = re.search(r'\((\d{4})\)$', item_name)
            release_year = int(release[1]) if release else None
        else:
            release_year = int(release[0])
        watched = None
        for link in row.select('a[href]'):
            match = re.search(r'/(?:diary/films|films/diary)/for/(\d{4})/(\d{1,2})/(\d{1,2})/', link['href'])
            if match:
                try:
                    watched = date(int(match[1]), int(match[2]), int(match[3])).isoformat()
                except ValueError as exc:
                    raise ScrapeError('Letterboxd’s diary dates could not be read reliably.', 'LETTERBOXD_CHANGED') from exc
                break
        if not watched:
            raise ScrapeError('Letterboxd’s diary dates could not be read reliably.', 'LETTERBOXD_CHANGED')
        rating = row.select_one('.rating')
        rewatch_cell = row.select_one('.col-rewatch, .td-rewatch')
        rewatch = (bool(rewatch_cell.select_one('.icon-rewatch, .rewatch'))
                   and 'icon-status-off' not in rewatch_cell.get('class', [])) if rewatch_cell else bool(row.select_one('.rewatch, .icon-rewatch'))
        liked = row.select_one('.col-like .icon-liked, .icon-liked, .like.liked-micro') is not None
        entries.append(DiaryEntry(slug, title, release_year,
                                  _rating_from_classes(rating.get('class', [])) if rating else None,
                                  watched, rewatch, liked))
    log.info('letterboxd_parsed entries=%s', len(entries))
    if entries:
        log.debug('letterboxd_first_entry %s', entries[0])
    return entries, soup


def get_diary(username, max_pages=200, progress=None):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', username):
        raise ScrapeError('Enter a valid Letterboxd username.', 'INVALID_REQUEST')
    entries, visited, viewing_ids = [], set(), set()
    # The current public diary route. /films/diary/ is a legacy route and can be challenged.
    url = f'{BASE_URL}/{username}/diary/'
    with LetterboxdClient() as client:
        for number in range(1, max_pages + 1):
            if url in visited:
                raise ScrapeError('Letterboxd repeated a diary page. Please retry later.', 'LETTERBOXD_CHANGED')
            visited.add(url)
            page = client.fetch(url)
            kind = page.kind or validate_letterboxd_page(page)
            rows, soup = parse_diary(page.html)
            if kind == 'empty':
                if entries:
                    raise ScrapeError('Letterboxd returned an empty page within a populated diary.', 'LETTERBOXD_CHANGED')
                return []
            if not rows:
                raise ScrapeError('The diary contained entries we could not read.', 'LETTERBOXD_CHANGED')
            ids = {row.get('data-viewing-id') for row in soup.select('tr.diary-entry-row') if row.get('data-viewing-id')}
            if ids & viewing_ids:
                raise ScrapeError('Letterboxd repeated diary entries across pages. Please retry later.', 'LETTERBOXD_CHANGED')
            viewing_ids.update(ids)
            entries.extend(rows)
            if progress:
                progress(stage='reading your diary', progress=None, completed=len(entries),
                         message=f'Page {number} · {len(entries)} diary entries')
            next_link = soup.select_one('.pagination .paginate-nextprev a.next, .pagination a.next')
            if not next_link or not next_link.get('href'):
                log.info('letterboxd_diary_complete username=%s pages=%s entries=%s', username, number, len(entries))
                return entries
            url = urljoin(page.url, next_link['href'])
            parsed = urlsplit(url)
            allowed = (f'/{username}/diary/', f'/{username}/films/diary/')
            if parsed.scheme != 'https' or parsed.netloc != 'letterboxd.com' or not parsed.path.startswith(allowed) or parsed.query:
                raise ScrapeError('Unexpected diary pagination. Please retry later.', 'LETTERBOXD_CHANGED')
        raise ScrapeError('This diary exceeds the 200-page limit; no incomplete annual was generated.', 'LETTERBOXD_CHANGED')
