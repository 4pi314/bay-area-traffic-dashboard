"""CI smoke check against the synthetic PostgreSQL snapshot and running container."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    out = Path("test-artifacts"); out.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1365, "height": 900})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        # Exercise deterministic list-only fallback without depending on public map CDNs.
        page.route("https://unpkg.com/**", lambda route: route.abort())
        page.route("https://*.tile.openstreetmap.org/**", lambda route: route.abort())
        page.goto(os.environ.get("APP_URL", "http://127.0.0.1:8000"))
        page.get_by_text("Showing 5 of 5 matching incidents").wait_for()
        assert page.locator("#incidents li").count() == 5
        assert "DEMO" in page.locator("#mode").inner_text()
        assert "Map unavailable" in page.locator("#map-note").inner_text()
        page.screenshot(path=str(out/"dashboard-desktop.png"), full_page=True)
        page.locator("input[name=road]").fill("US-101")
        page.get_by_role("button", name="Apply filters").click()
        page.get_by_text("Showing 2 of 2 matching incidents").wait_for()
        assert page.locator("#incidents li").count() == 2
        page.locator("input[name=road]").fill("no-match")
        page.get_by_role("button", name="Apply filters").click()
        page.get_by_text("No incidents match these filters.").wait_for()
        page.set_viewport_size({"width": 390, "height": 844})
        page.locator("input[name=road]").fill("")
        page.get_by_role("button", name="Apply filters").click()
        page.get_by_text("Showing 5 of 5 matching incidents").wait_for()
        assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
        road = page.locator('input[name=road]').bounding_box()
        kind = page.locator('select[name=type]').bounding_box()
        assert road and kind and road['y']+road['height'] <= kind['y'], 'Mobile filters overlap'
        page.screenshot(path=str(out/"dashboard-mobile.png"), full_page=True)
        assert not errors, errors
        # Load the pinned Leaflet distribution from the CI runner. Substitute a
        # transparent tile so interaction tests never consume a map provider quota.
        leaflet_dir = Path(os.environ["LEAFLET_DIST"])
        map_page = browser.new_page(viewport={"width": 1280, "height": 840})
        map_page.on("pageerror", lambda error: errors.append(str(error)))
        map_page.route("https://unpkg.com/**/leaflet.js", lambda route: route.fulfill(
            path=str(leaflet_dir / "leaflet.js"), content_type="application/javascript"))
        map_page.route("https://unpkg.com/**/leaflet.css", lambda route: route.fulfill(
            path=str(leaflet_dir / "leaflet.css"), content_type="text/css"))
        tile = '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"/>'
        for pattern in ["https://basemap.nationalmap.gov/**", "https://tile.openstreetmap.org/**"]:
            map_page.route(pattern, lambda route: route.fulfill(body=tile, content_type="image/svg+xml"))
        map_page.clock.install()
        map_page.goto(os.environ.get("APP_URL", "http://127.0.0.1:8000"))
        map_page.get_by_text("Showing 5 of 5 matching incidents").wait_for()
        assert map_page.locator(".incident-marker").count() > 0
        map_page.locator('#map img[src*="USGSImageryOnly"]').first.wait_for()
        map_page.get_by_role("button", name="Streets").click()
        map_page.locator('#map img[src*="tile.openstreetmap.org"]').first.wait_for()
        map_page.locator(".incident-link").first.click()
        headline = map_page.locator(".leaflet-popup-content").inner_text()
        assert headline
        with map_page.expect_response(lambda res: "/api/incidents?" in res.url):
            map_page.clock.fast_forward(120_000)
        assert map_page.locator(".leaflet-popup-content").inner_text() == headline
        map_page.get_by_role("button", name="Aerial").click()
        assert map_page.locator("#aerial").get_attribute("aria-pressed") == "true"
        assert not errors, errors
        browser.close()
    print(json.dumps({"browser_smoke": "passed", "checks": ["demo label", "CDN failure fallback", "filters", "empty results", "mobile overflow", "no JS errors"]}))


if __name__ == "__main__":
    main()
