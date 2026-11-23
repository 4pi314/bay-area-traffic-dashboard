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
        browser.close()
    print(json.dumps({"browser_smoke": "passed", "checks": ["demo label", "CDN failure fallback", "filters", "empty results", "mobile overflow", "no JS errors"]}))


if __name__ == "__main__":
    main()
