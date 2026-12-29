"""Writes what is on the OTLO screen you have open now into page_details.txt."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
    tabs = [t for t in browser.contexts[0].pages if "/otlo/" in t.url]
    if not tabs:
        raise SystemExit("Open the OTLO screen in the test Chrome first.")
    page = next((t for t in tabs if t.evaluate("document.visibilityState") == "visible"), tabs[-1])
    elements = page.evaluate("""() => [...document.querySelectorAll('input, button, [role], [data-testid]')]
        .map(e => [e.tagName.toLowerCase(), e.getAttribute('type'), e.getAttribute('role'),
                   e.getAttribute('data-testid'), e.getAttribute('placeholder'),
                   e.getAttribute('aria-checked') ?? e.getAttribute('aria-pressed'),
                   e.disabled ? 'disabled' : '', (e.innerText || '').trim().slice(0, 60)]
        .map(v => v ?? '-').join(' | '))""")
    with open("page_details.txt", "a", encoding="utf-8") as f:
        f.write(f"\n===== {page.url} =====\n")
        f.write(page.locator("body").aria_snapshot() + "\n--- elements ---\n")
        f.write("\n".join(elements) + "\n")
print("Added this screen to page_details.txt")
