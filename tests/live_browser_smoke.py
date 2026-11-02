"""Opt-in real-data browser check. Requires Flask and Vite; no API mocks."""
import json
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

if __name__=='__main__':
    artifacts=Path('artifacts');artifacts.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={'width':1440,'height':1000},reduced_motion='reduce')
        exceptions=[]; statuses=[]; results=[]; submissions=[]; console=[]
        page.on('pageerror',lambda error: exceptions.append(str(error)))
        page.on('console',lambda message: console.append({'type':message.type,'text':message.text[:300]}))
        def capture(response):
            if '/api/wrapped' not in response.url:
                return
            payload=response.json()
            if response.request.method=='POST':
                submissions.append(response.request.post_data_json)
                print('UI_SUBMISSION',submissions[-1],response.status,flush=True)
            elif response.url.endswith('/status'):
                statuses.append(payload)
                print('UI_STATUS',payload['status'],payload.get('stage'),payload.get('progress'),payload.get('error'),flush=True)
            elif 'stats' in payload:
                results.append(payload)
        page.on('response',capture)
        page.goto('http://127.0.0.1:3000')
        page.get_by_label('Letterboxd username').fill('rafookie')
        page.get_by_label('Year').select_option('2026')
        started=time.monotonic()
        page.get_by_role('button',name='Create my wrapped').click()
        expect(page.get_by_role('heading',name='Developing your year.')).to_be_visible()
        expect(page.locator('.annual-opening h1')).to_contain_text('rafookie',timeout=120000)
        expect(page.locator('.numbers dd').first).to_have_text('14')
        assert submissions[0]=={'username':'rafookie','year':2026},submissions
        assert results and results[0]['diary_entries']==190
        assert results[0]['enrichment']['matched']==13
        assert any(s['status']=='running' for s in statuses)
        assert statuses[-1]['status']=='complete'
        assert max(s.get('completed') or 0 for s in statuses) > 0
        elapsed=time.monotonic()-started
        page.wait_for_timeout(300)
        page.screenshot(path=str(artifacts/'rafookie-live-opening.png'))
        page.get_by_role('link',name='Favorites',exact=True).click()
        expect(page.locator('#favorites')).to_be_visible()
        page.wait_for_timeout(500)
        assert page.locator('#favorites .film').count()==5
        page.screenshot(path=str(artifacts/'rafookie-live-favorites.png'))
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        print('UI_SUCCESS',json.dumps({'diary_entries':results[0]['diary_entries'],'year':results[0]['year'],
              'watches':results[0]['stats']['total_films'],'matched':results[0]['enrichment']['matched'],
              'ui_elapsed_seconds':round(elapsed,2)}),flush=True)
        page.get_by_role('button',name='Start over').click()
        page.get_by_label('Letterboxd username').fill('lbwrapped-nonexistent-8f3c2917')
        page.get_by_role('button',name='Create my wrapped').click()
        expect(page.get_by_role('alert')).to_contain_text('could not be found',timeout=90000)
        assert statuses[-1]['error']['code']=='PROFILE_NOT_FOUND'
        assert not exceptions,exceptions
        (artifacts/'live-browser-report.json').write_text(json.dumps({'submissions':submissions,'statuses':[{k:v for k,v in s.items() if k!='preview'} for s in statuses],
                  'console':console,'uncaught_exceptions':exceptions,'ui_elapsed_seconds':elapsed},indent=2))
        print('UI_INVALID_PROFILE PROFILE_NOT_FOUND; no uncaught browser exceptions',flush=True)
        browser.close()
