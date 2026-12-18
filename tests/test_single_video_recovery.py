"""Browser-only mocks; never uses an account or generates a real video."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright

html = (Path(__file__).resolve().parents[1] / 'admin.html').read_text()
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    posts = []
    outage = [True]
    def handle(route):
        request = route.request
        if request.url.endswith('/admin'):
            return route.fulfill(content_type='text/html', body=html)
        if request.url.endswith('/v1/videos') and request.method == 'POST':
            posts.append(request.post_data_json)
            return route.fulfill(content_type='application/json', body=json.dumps({'id': f'fixture-{len(posts)}'}))
        if '/v1/videos/fixture-' in request.url:
            if outage[0]:
                return route.fulfill(status=503, body='unavailable')
            if request.url.endswith('fixture-1'):
                return route.fulfill(content_type='application/json', body=json.dumps({'status':'failed','error':'Video quota exhausted; no enabled alternative account'}))
            return route.fulfill(content_type='application/json', body='{"status":"completed","result":{"url":""}}')
        return route.fulfill(content_type='application/json', body='{}')
    page.route('**/*', handle)
    page.goto('http://127.0.0.1:18610/admin')
    page.evaluate("""() => {const original=setTimeout;window.setTimeout=(f,ms,...args)=>original(f,ms===4000?1:ms,...args)}""")
    page.locator('button[data-t=play]').click()
    page.locator('#vidBtn').click()
    page.wait_for_function('singleVideoTaskId && !document.getElementById("vidBtn").disabled')
    assert len(posts) == 1
    assert 'Tiếp tục' in page.locator('#vidBtn').inner_text()
    outage[0] = False
    page.locator('#vidBtn').click()
    page.wait_for_function('!singleVideoTaskId && !document.getElementById("vidBtn").disabled')
    assert len(posts) == 1
    assert 'quota exhausted' in page.locator('#vidRes').inner_text()
    page.locator('#vidBtn').click()
    page.wait_for_function('!singleVideoTaskId && !document.getElementById("vidBtn").disabled')
    assert len(posts) == 2 and 'Video hoàn thành' in page.locator('#vidRes').inner_text()
    assert not errors, errors
    print('PASS: bounded polling outage, same-task resume without duplicate creation, terminal quota failure unlocks UI, subsequent video completes.')
    browser.close()
