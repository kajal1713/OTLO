import os

import pytest
from playwright.sync_api import sync_playwright

from pages import Otlo

BASE_URL = os.environ.get("OTLO_URL", "https://alpha.whiteorangesoftware.com/otlo/")
CHROME = "http://127.0.0.1:9222"  # the window opened by open_chrome.py


@pytest.fixture(scope="session")
def playwright_session():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def logged_in_context(playwright_session):
    try:
        browser = playwright_session.chromium.connect_over_cdp(CHROME)
    except Exception:
        pytest.exit("Test Chrome is not open. Run: python open_chrome.py  and log in.")
    return browser.contexts[0]


@pytest.fixture
def new_app(playwright_session, logged_in_context, request):
    """Returns a function that opens a new tab (logged in) or a clean browser (logged out)."""
    pages, extra_browsers = [], []

    def make(width=1366, height=768, logged_in=True):
        if logged_in:
            page = logged_in_context.new_page()
        else:
            browser = playwright_session.chromium.launch(headless=os.environ.get("HEADLESS") == "1")
            extra_browsers.append(browser)
            page = browser.new_page()
        page.set_viewport_size({"width": width, "height": height})
        page.set_default_timeout(10_000)
        pages.append(page)
        return Otlo(page, BASE_URL)

    yield make

    # Screenshot of the last screen of every test, named after the test.
    os.makedirs("screenshots", exist_ok=True)
    for i, page in enumerate(pages):
        try:
            page.screenshot(path=f"screenshots/{request.node.name}_{i}.png")
        except Exception:
            pass
        page.close()
    for browser in extra_browsers:
        browser.close()


@pytest.fixture
def app(new_app):
    return new_app()
