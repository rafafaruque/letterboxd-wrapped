"""
Letterboxd scraper — pulls a user's diary (watched films + ratings + dates)
and, for each unique film, its genres and Letterboxd/Nanocrowd themes.

Uses Playwright to handle Cloudflare bot protection that blocks simple HTTP requests.

Note: make sure to run `playwright install chromium` before first use, or the script
will do it automatically on first run.
"""

import re
import time
from bs4 import BeautifulSoup
from dataclasses import dataclass
from typing import Optional
from playwright.sync_api import sync_playwright

BASE_URL = "https://letterboxd.com"
REQUEST_DELAY_SECONDS = 0.3  # Reduced from 1.0 for faster generation


@dataclass
class DiaryEntry:
    film_slug: str
    title: str
    year: Optional[int]
    rating: Optional[float]  # 0.5 to 5.0 in half-star steps, None if unrated
    watched_date: Optional[str]
    rewatch: bool = False
    liked: bool = False


class ScrapeError(Exception):
    pass


def _get_page_content(url: str) -> str:
    """Fetch page using Playwright (handles Cloudflare challenges)."""
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--disable-blink-features=AutomationControlled"])
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800},
        )
        page = context.new_page()
        # Mask webdriver
        page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => false})")
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        time.sleep(3)  # wait for CF challenge to complete
        content = page.content()
        browser.close()
    time.sleep(REQUEST_DELAY_SECONDS)
    return content


def _rating_from_classes(classes: list[str]) -> Optional[float]:
    """Letterboxd encodes star ratings as a class like 'rated-8' (out of 10 half-stars)."""
    for c in classes:
        m = re.search(r"rated-(?:\D*-)?(\d+)$", c)
        if m:
            return int(m.group(1)) / 2
    return None


def get_diary(username: str, max_pages: int = 60) -> list[DiaryEntry]:
    """
    Scrapes https://letterboxd.com/{username}/films/diary/, following pagination
    until a page comes back with no entries (end of diary) or max_pages is hit.
    """
    entries: list[DiaryEntry] = []
    for page in range(1, max_pages + 1):
        url = f"{BASE_URL}/{username}/films/diary/page/{page}/" if page > 1 else f"{BASE_URL}/{username}/films/diary/"
        print(f"  Fetching page {page}...", flush=True)

        try:
            content = _get_page_content(url)
        except Exception as e:
            if "404" in str(e) or "not found" in str(e).lower():
                raise ScrapeError(f"404 — does this profile exist and is it public? ({url})")
            raise ScrapeError(f"Failed to fetch {url}: {e}")

        soup = BeautifulSoup(content, "html.parser")
        rows = soup.select("tr.diary-entry-row")
        if not rows:
            break

        for row in rows:
            # Look for the poster div with film data
            poster = row.select_one("div[data-item-slug]")
            if not poster:
                continue

            slug = poster.get("data-item-slug", "")
            if not slug:
                continue
            title = poster.get("data-item-name", "") or slug.replace("-", " ").title()
            # Extract year from title if it's in the format "Title (Year)"
            year = None
            if "(" in title and ")" in title:
                try:
                    year = int(title.split("(")[-1].rstrip(")"))
                except (ValueError, IndexError):
                    pass

            rating_el = row.select_one(".rating, span.rating")
            rating = _rating_from_classes(rating_el.get("class", [])) if rating_el else None

            date_link = row.select_one("td.td-day a, td.td-calendar a")
            watched_date = None
            if date_link and date_link.get("href"):
                # href looks like /username/films/diary/for/2026/07/29/
                parts = [p for p in date_link["href"].split("/") if p]
                digits = [p for p in parts if p.isdigit()]
                if len(digits) >= 3:
                    watched_date = "-".join(digits[-3:])

            rewatch = row.select_one("td.td-rewatch .icon-rewatch, .rewatch") is not None
            liked = row.select_one(".icon-liked, .like.liked-micro") is not None

            entries.append(DiaryEntry(
                film_slug=slug, title=title, year=year, rating=rating,
                watched_date=watched_date, rewatch=rewatch, liked=liked,
            ))

    return entries


def get_film_genres_and_themes(slug: str) -> dict:
    """
    Scrapes the Genres tab of a film page (letterboxd.com/film/{slug}/genres/)
    for Letterboxd's own genre tags plus Nanocrowd-powered themes/nanogenres.
    Returns {"genres": [...], "themes": [...]}.
    """
    result: dict[str, list[str]] = {"genres": [], "themes": []}
    try:
        url = f"{BASE_URL}/film/{slug}/genres/"
        content = _get_page_content(url)
        soup = BeautifulSoup(content, "html.parser")
    except ScrapeError:
        return result

    for heading_text, key in (("Genres", "genres"), ("Themes", "themes")):
        heading = soup.find(["h3", "h2"], string=re.compile(heading_text, re.I))
        if not heading:
            continue
        container = heading.find_next(["div", "ul"])
        if container:
            tags = [a.get_text(strip=True) for a in container.select("a") if a.get_text(strip=True)]
            result[key] = tags

    # Nanogenres often live in their own section separate from "Themes" —
    # merge them in under the same "themes" bucket for our purposes.
    nanogenre_heading = soup.find(["h3", "h2"], string=re.compile("Nanogenre", re.I))
    if nanogenre_heading:
        container = nanogenre_heading.find_next(["div", "ul"])
        if container:
            result["themes"] += [
                a.get_text(strip=True) for a in container.select("a") if a.get_text(strip=True)
            ]

    return result
