"""Browser state and responsive checks against a running Vite server; APIs are fixtures."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from aggregate import aggregate_stats

rows = [dict(title=f'Film {i+1}', film_slug=f'film-{i}', year=2000+i, rating=(i+1)/2,
             runtime=100+i, genres=['Drama','Romance'], director='A Director', cast=['An Actor'],
             keywords=['family','city'], watched_date='2026-01-01', rewatch=i==1,
             poster_url='https://image.tmdb.org/t/p/w342/missing.jpg') for i in range(10)]
annual = dict(username='a_very_long_letterboxd_username', year=2026, stats=aggregate_stats(rows),
              warnings=[], recommendations=[dict(id=100+i,title=f'Discovery {i}',year=2020,reason='TMDB recommends this alongside Film 10, which you rated highly.') for i in range(5)])
artifacts = Path('artifacts'); artifacts.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(channel=os.getenv('PLAYWRIGHT_CHANNEL') or None)
    for width in (375,768,1440):
        context = browser.new_context(viewport={'width':width,'height':1000}, reduced_motion='reduce')
        page = context.new_page()
        errors = []
        page.on('pageerror',lambda error: errors.append(str(error)))
        mode = {'value':'loading'}
        def api(route):
            url = route.request.url
            if route.request.method == 'POST':
                assert route.request.post_data_json['username'] == 'rafa'
                assert isinstance(route.request.post_data_json['year'], int)
                route.fulfill(status=202,json={'job_id':'test'})
            elif url.endswith('/status'):
                if mode['value']=='error':
                    route.fulfill(json={'status':'error','error':{'code':'PROFILE_NOT_FOUND','message':'That Letterboxd profile could not be found. Check the username.'}})
                elif mode['value']=='loading':
                    route.fulfill(json={'status':'running','stage':'matching films','progress':72,'completed':7,'total':10,'message':'Film 8','preview':annual})
                else:
                    route.fulfill(json={'status':'complete','progress':100})
            else:
                payload = dict(annual)
                if mode['value']=='partial':
                    payload['warnings']=['Film details available for 0 of 10 unique films.']
                    payload['stats']=aggregate_stats([dict(title='Unmatched',rating=None)])
                    payload['recommendations']=[]
                route.fulfill(json=payload)
        page.route('**/api/wrapped**',api)
        page.route('https://image.tmdb.org/**',lambda route: route.fulfill(status=404,body='missing'))
        def no_overflow():
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Overflow at {width}'
        page.goto('http://127.0.0.1:3000')
        expect(page.get_by_role('heading',name='See your year through the films you watched.')).to_be_visible()
        assert not page.locator('.archive-art, .landing-top, .landing-bottom, .site-footer').count()
        assert 'by rafa' not in page.locator('body').inner_text()
        no_overflow()
        page.screenshot(path=str(artifacts/f'landing-{width}.png'),full_page=True)
        page.get_by_label('Year',exact=True).select_option('2025')
        page.get_by_label('Letterboxd username').fill('rafa')
        page.get_by_role('button',name='Create my wrapped').click()
        expect(page.get_by_role('heading',name='Developing your year.')).to_be_visible()
        expect(page.get_by_text('72%',exact=True)).to_be_visible()
        expect(page.get_by_role('list',name='Generation stages').locator('[aria-current=step]')).to_contain_text('Matching films')
        page.screenshot(path=str(artifacts/f'loading-{width}.png'),full_page=True)
        no_overflow()
        mode['value']='success'
        expect(page.get_by_role('heading',name='Your year in numbers')).to_be_visible(timeout=6000)
        expect(page.get_by_role('heading',name='Recurring themes')).to_have_count(1)
        assert page.locator('.frame-number').count() == 0
        assert page.locator('.annual-section').count() == 10
        expect(page.get_by_role('img',name='0.5 stars: 1 watch',exact=True)).to_have_count(1)
        expect(page.locator('.opening-posters .film')).to_have_count(3)
        page.wait_for_timeout(200)
        no_overflow()
        page.screenshot(path=str(artifacts/f'annual-{width}.png'),full_page=True)
        expect(page.locator('.poster-placeholder').first).to_be_visible()
        page.get_by_role('button',name='Copy summary').click()
        expect(page.get_by_role('status')).to_contain_text('summary', ignore_case=True)
        page.get_by_role('button',name='Start over').click()
        mode['value']='partial'
        page.get_by_label('Letterboxd username').fill('rafa')
        page.get_by_role('button',name='Create my wrapped').click()
        expect(page.get_by_text('Film details available for 0 of 10 unique films.')).to_be_visible()
        no_overflow()
        page.get_by_role('button',name='Start over').click()
        mode['value']='error'
        page.get_by_label('Letterboxd username').fill('rafa')
        page.get_by_role('button',name='Create my wrapped').click()
        expect(page.get_by_role('alert')).to_contain_text('profile could not be found')
        no_overflow()
        mode['value']='success'
        page.get_by_role('button',name='Create my wrapped').click()
        expect(page.get_by_role('heading',name='Your year in numbers')).to_be_visible()
        assert not errors, errors
        print(f'{width}px: landing, real progress, success, partial, error, retry, missing images, no overflow — PASS')
        context.close()
    browser.close()
