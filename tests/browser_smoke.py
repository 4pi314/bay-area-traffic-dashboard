"""Deterministic UI checks: real map engines, substituted basemaps, no provider calls."""
import base64
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

TILE = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAQAAAAEACAYAAABccqhmAAADIElEQVR4nO3UoREAIBDAsN9/RSzHGjAGohHxVZ119gWa5ncA8I8BQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQJgBQNgDtFg2nRvDqnYAAAAASUVORK5CYII=')


def main():
    out = Path('test-artifacts'); out.mkdir(exist_ok=True)
    errors = []
    url = os.environ.get('APP_URL', 'http://127.0.0.1:8000')
    with sync_playwright() as p:
        options = {'headless': True, 'args': ['--enable-unsafe-swiftshader', '--use-gl=angle', '--use-angle=swiftshader']}
        if os.environ.get('CHROME_BIN'): options['executable_path'] = os.environ['CHROME_BIN']
        else: options['channel'] = 'chrome'
        browser = p.chromium.launch(**options)
        page = browser.new_page(viewport={'width': 1440, 'height': 1050})
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.route('https://unpkg.com/**', lambda r: r.abort())
        page.goto(url)
        page.get_by_text('Showing 5 of 5 matching incidents').wait_for()
        assert page.locator('#incidents li').count() == 5
        assert 'DEMO' in page.locator('#mode').inner_text()
        assert 'Map unavailable' in page.locator('#map-note').inner_text()
        page.get_by_role('button', name='Refine results').click()
        page.locator('input[name=road]').fill('US-101')
        page.get_by_role('button', name='Apply filters').click()
        page.get_by_text('Showing 2 of 2 matching incidents').wait_for()
        assert page.locator('#stat-construction').inner_text() == '2'
        page.locator('input[name=road]').fill('no-match')
        page.get_by_role('button', name='Apply filters').click()
        page.locator('#empty-state').wait_for(state='visible')
        assert page.locator('#stat-total').inner_text() == '0'
        page.get_by_role('button', name='Clear filters', exact=True).click()
        page.get_by_text('Showing 5 of 5 matching incidents').wait_for()
        page.screenshot(path=str(out/'dashboard-fallback.png'), full_page=True)
        page.set_viewport_size({'width': 390, 'height': 844})
        assert not page.evaluate('document.documentElement.scrollWidth > innerWidth')
        road = page.locator('input[name=road]').bounding_box(); kind = page.locator('select[name=type]').bounding_box()
        assert road and kind and road['y'] + road['height'] <= kind['y'], 'Mobile filters overlap'
        page.screenshot(path=str(out/'dashboard-mobile.png'), full_page=True)
        # Test a stale/failed refresh without deleting the visible snapshot.
        page.route('**/api/incidents?**', lambda r: r.fulfill(status=503, body='unavailable'))
        page.get_by_role('button', name='Refresh snapshot').click()
        page.get_by_text('Refresh delayed · Showing the last loaded snapshot').wait_for()
        assert page.locator('#incidents li').count() == 5
        # Pinned Leaflet and MapLibre from the test runner, no external tile requests.
        leaflet = Path(os.environ['LEAFLET_DIST'])
        globe = Path(os.environ['MAPLIBRE_DIST'])
        def assets(route):
            name = route.request.url.rsplit('/', 1)[-1]
            root = globe if 'maplibre-gl@' in route.request.url else leaflet
            route.fulfill(path=str(root/name), content_type='text/css' if name.endswith('.css') else 'application/javascript')
        def setup(context):
            context.route('https://unpkg.com/**', assets)
            context.route('https://tile.openstreetmap.org/**', lambda r: r.fulfill(body=TILE, content_type='image/png'))
            context.route('https://server.arcgisonline.com/**', lambda r: r.fulfill(body=TILE, content_type='image/png'))
        flat = browser.new_context(viewport={'width': 1440, 'height': 1050}, reduced_motion='reduce')
        setup(flat)
        flat.route('https://unpkg.com/maplibre-gl@**', lambda r: r.abort())
        fp = flat.new_page(); fp.on('pageerror', lambda e: errors.append(str(e)))
        fp.goto(url); fp.get_by_text('Showing 5 of 5 matching incidents').wait_for()
        fp.locator('.incident-marker').first.wait_for()
        assert fp.locator('.incident-marker').count() == 5
        fp.get_by_role('button', name='Aerial', exact=True).click()
        assert fp.locator('#aerial').get_attribute('aria-pressed') == 'true'
        fp.locator('.incident-link').first.click()
        fp.locator('.leaflet-popup-content').wait_for()
        selected = fp.locator('.leaflet-popup-content').inner_text()
        fp.get_by_role('button', name='Refresh snapshot').click()
        assert fp.locator('.leaflet-popup-content').inner_text() == selected
        with fp.expect_response(lambda r: '/api/incidents?' in r.url and 'bbox=' in r.url):
            fp.get_by_role('button', name='Search this map area', exact=True).click()
        assert fp.locator('#area-filter').get_attribute('aria-pressed') == 'true'
        with fp.expect_response(lambda r: '/api/incidents?' in r.url and 'bbox=' not in r.url):
            fp.get_by_role('button', name='Clear map area').click()
        fp.get_by_text('Showing 5 of 5 matching incidents').wait_for()
        assert fp.locator('#stat-total').inner_text() == '5'
        fp.screenshot(path=str(out/'dashboard-2d.png'), full_page=True)
        ctx = browser.new_context(viewport={'width': 1440, 'height': 1050})
        setup(ctx)
        gp = ctx.new_page(); gp.on('pageerror', lambda e: errors.append(str(e)))
        gp.goto(url)
        try: gp.get_by_text('Showing 5 of 5 matching incidents').wait_for(timeout=10000)
        except Exception:
            print('Globe page errors:', errors)
            gp.screenshot(path=str(out/'globe-error.png'), full_page=True)
            raise
        gp.locator('.maplibregl-canvas').wait_for()
        gp.get_by_role('button', name='Skip introduction').wait_for()
        gp.screenshot(path=str(out/'dashboard-globe.png'), full_page=True)
        gp.get_by_role('button', name='Skip introduction').click()
        assert gp.locator('#flight').is_hidden()
        gp.locator('.incident-link').first.click()
        gp.locator('.maplibregl-popup-content').wait_for()
        assert gp.locator('#incidents li.is-selected').count() == 1
        gp.get_by_role('button', name='Streets', exact=True).click()
        gp.screenshot(path=str(out/'dashboard-desktop.png'), full_page=True)
        gp.set_viewport_size({'width': 390, 'height': 844})
        assert not gp.evaluate('document.documentElement.scrollWidth > innerWidth')
        gp.screenshot(path=str(out/'dashboard-map-mobile.png'), full_page=True)
        # Reduced motion avoids the automatic flight, but keeps a working map.
        reduced = browser.new_context(reduced_motion='reduce'); setup(reduced)
        rp = reduced.new_page(); rp.goto(url); rp.locator('.maplibregl-canvas').wait_for()
        rp.get_by_role('button', name='Earth view', exact=False).wait_for()
        assert rp.locator('#flight').is_hidden()
        assert not errors, errors
        browser.close()
    print(json.dumps({'browser_smoke': 'passed', 'checks': ['real WebGL globe', 'skip introduction', 'reduced motion', '2D fallback', 'list-only fallback', 'filters and counts', 'empty state', 'map area', 'map/list selection', 'refresh retention', 'mobile overflow', 'no JS errors']}))


if __name__ == '__main__':
    main()
