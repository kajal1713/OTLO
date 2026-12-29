"""The whole onboarding flow. Run:  python -m pytest test_full_flow.py -m "" -s"""
import csv
import os
import random
import re
from collections import Counter

import pytest
from playwright.sync_api import TimeoutError, expect

# ---------- Change your test data here ----------
VILLAGE = ""   # leave empty to pick a random village from the CSV list
DISTRICT = ""  # fill this too if you type a village above, e.g. "Anand"
STILL_LIVE_IN_VILLAGE = True   # False = choose the CITY below instead
CITY = "Surat"
VILLAGE_FILE = "otlo-villages.csv"
# -----------------------------------------------


def pick_village():
    if VILLAGE:
        return VILLAGE, DISTRICT
    if not os.path.exists(VILLAGE_FILE):
        return "Sath", "Anand"
    with open(VILLAGE_FILE, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    names = Counter(r["nameEn"] for r in rows)
    # active villages whose name appears only once, so the right result is clear
    good = [r for r in rows if r["active"] == "true" and names[r["nameEn"]] == 1 and r["nameEn"].isalpha()]
    row = random.choice(good)
    return row["nameEn"], row["districtEn"]


INTRO = ["Welcome to Otlo", "Stay in the loop", "Programs made easy", "Suvichar", "Member Directory"]
NATIVE = "I still live in my native village"


def save_evidence(page, name):
    """Screenshot plus the screen details, so a failure can be fixed from facts."""
    os.makedirs("screenshots/flow", exist_ok=True)
    page.screenshot(path=f"screenshots/flow/{name}.png")
    if name.startswith("FAILED"):
        elements = page.evaluate("""() => [...document.querySelectorAll('input, button, label, li, [role], [data-testid]')]
            .map(e => [e.tagName.toLowerCase(), e.type, e.getAttribute('role'), e.getAttribute('data-testid'),
                       e.getAttribute('placeholder'), e.disabled ? 'disabled' : '',
                       (e.innerText || '').trim().slice(0, 80)].map(v => v || '-').join(' | '))""")
        with open("page_details.txt", "w", encoding="utf-8") as f:
            f.write(page.url + "\n" + page.locator("body").aria_snapshot() + "\n" + "\n".join(elements))


# ---------- Test 1: first-time user ----------
def test_FLOW1_intro_screens(new_app):
    app = new_app(logged_in=False)  # clean browser, like a first-time user
    page = app.page
    page.goto(app.base_url + "login/")
    for number, heading in enumerate(INTRO, start=1):
        expect(page.get_by_text(f"Step {number} of 5")).to_be_visible()
        expect(page.get_by_text(heading, exact=True).first).to_be_visible()
        save_evidence(page, f"intro_{number}")
        if number == 2:  # Back must work
            app.button("Back").click()
            expect(page.get_by_text("Step 1 of 5")).to_be_visible()
            app.button("Next").click()
        app.button("Next" if number < 5 else "Get Started").click()
    expect(page.get_by_text("Choose how you'd like to sign in.")).to_be_visible()


# ---------- Step 3 ----------
def step3_village_and_city(app):
    page = app.page
    village, district = pick_village()
    print(f"Village: {village} ({district})")

    # The search box may be a real input, or a button that opens the search.
    opener = (page.get_by_placeholder("Search your village")
              .or_(page.get_by_text("Search your village", exact=True))).filter(visible=True).first
    app.title("place").wait_for()
    try:
        opener.wait_for()
    except TimeoutError:  # a village is already saved: choose again
        page.get_by_text("Change", exact=True).first.click()
    opener.click()
    page.wait_for_timeout(500)
    page.keyboard.type(village, delay=150)  # types wherever the cursor is
    page.wait_for_timeout(1500)
    save_evidence(page, "village_results")

    both = re.compile(rf"{village}[\s\S]*{district}", re.I)
    result = (page.get_by_role("option").filter(has_text=both)
              .or_(page.get_by_role("button").filter(has_text=both))
              .or_(page.locator("li").filter(has_text=both))
              .or_(page.get_by_text(re.compile(district, re.I)))).filter(visible=True)
    result.first.click()
    expect(page.get_by_text(NATIVE).first).to_be_visible()  # village is selected

    if STILL_LIVE_IN_VILLAGE:
        if not app.button("Continue").is_enabled():
            page.get_by_text(NATIVE, exact=True).first.click()
    else:
        if page.get_by_text(NATIVE, exact=True).count() > 1:  # already ticked
            page.get_by_text(NATIVE, exact=True).first.click()
        chip = (page.get_by_role("button", name=CITY, exact=True)
                .or_(page.get_by_role("radio", name=CITY, exact=True))
                .or_(page.get_by_text(CITY, exact=True)))
        chip.first.click()
    expect(app.button("Continue")).to_be_enabled()
    save_evidence(page, "place_filled")
    app.button("Continue").click()


# ---------- Test 2: after Google login ----------
@pytest.mark.finish
def test_FLOW2_onboarding_to_feed(app):
    page = app.page

    def interests():
        app.choice("Business").click()
        app.button("Continue").click()

    def groups():
        app.choice("Village").click()
        app.button("Continue").click()

    def name():
        app.fill_name("Emma", "Eilly", "Watson")
        app.button("Continue").click()

    actions = {
        "welcome": lambda: app.button("Let's start").click(),
        "name": name,
        "interests": interests,
        "groups": groups,
        "place": lambda: step3_village_and_city(app),
        "review": lambda: app.button("See my groups").click(),
        "notify": lambda: app.button("Not now").click(),
        "found": lambda: page.get_by_text("Go to Discover").click(),
        "discover": lambda: page.get_by_text("Feed", exact=True).last.click(),
    }

    screen = "start"
    try:
        app.open()
        for _ in range(15):
            screen = app.current_screen()
            print("Screen:", screen)
            save_evidence(page, screen)
            if screen == "feed":
                break
            actions[screen]()
            app.title(screen).wait_for(state="hidden")
        assert screen == "feed", f"Flow stopped at {screen}"
        app.button("Find groups").click()
        expect(app.title("discover")).to_be_visible()
    except Exception:
        save_evidence(page, f"FAILED_at_{screen}")
        print(f"\nStopped at screen: {screen}. Please attach page_details.txt")
        raise
