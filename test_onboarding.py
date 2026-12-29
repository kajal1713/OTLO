import re
import time

import pytest
from playwright.sync_api import expect

VIEWPORTS = [(360, 640), (768, 1024), (1366, 768)]


def stays_on(app, screen):
    """Press Continue (if enabled) and check we did not move forward."""
    button = app.button("Continue")
    if button.is_enabled():
        button.click()
        app.page.wait_for_timeout(1500)
    expect(app.title(screen)).to_be_visible()


# ---------- Welcome ----------
def test_OB01_welcome_content(app):
    app.go_to("welcome")
    for text in ["તમારો સમાજ, તમારી ભાષામાં", "Find your samaj, village and society",
                 "Never miss a program or Snehmilan", "Your details stay private"]:
        expect(app.page.get_by_text(text).first).to_be_visible()
    expect(app.button("Let's start")).to_be_enabled()


def test_OB02_lets_start_opens_name(app):
    app.go_to("welcome")
    app.button("Let's start").click()
    expect(app.title("name")).to_be_visible()


def test_OB03_gujarati_toggle(app):
    app.go_to("welcome")
    app.choice("ગુ").click()
    try:
        expect(app.title("welcome")).to_be_hidden()
    finally:
        app.choice("EN").click()


# ---------- Name ----------
def test_OB04_valid_name(app):
    app.go_to("name")
    app.fill_name()
    app.choice("Female").click()
    app.field("Birth year").fill("1995")
    app.button("Continue").click()
    expect(app.title("interests")).to_be_visible()


@pytest.mark.parametrize("label", ["First name", "Surname"], ids=["OB05_first", "OB06_surname"])
def test_OB05_required_field_empty(app, label):
    app.go_to("name")
    app.fill_name()
    app.field(label).fill("")
    stays_on(app, "name")


def test_OB07_spaces_only_name(app):
    app.go_to("name")
    app.fill_name(first="   ")
    stays_on(app, "name")


def test_OB08_digits_and_symbols_in_name(app):
    app.go_to("name")
    app.fill_name(first="1234@#$")
    stays_on(app, "name")


def test_OB09_very_long_name(app):
    app.go_to("name")
    app.field("First name").fill("A" * 300)
    assert len(app.field("First name").input_value()) <= 100, "No length limit on first name"


def test_OB10_script_in_name(app):
    dialogs = []
    app.page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
    app.go_to("name")
    app.fill_name(first="<img src=x onerror=alert(1)>")
    app.button("Continue").click()
    app.page.wait_for_timeout(1500)
    assert not dialogs, "Script ran from the name field"


@pytest.mark.parametrize("year", ["1800", "2050", "85"], ids=["OB11_too_old", "OB12_future", "OB13_two_digits"])
def test_OB11_invalid_birth_year(app, year):
    app.go_to("name")
    app.fill_name()
    app.field("Birth year").fill(year)
    stays_on(app, "name")


def test_OB14_birth_year_rejects_letters(app):
    app.go_to("name")
    app.field("Birth year").press_sequentially("abcd")
    assert not re.search("[a-z]", app.field("Birth year").input_value()), "Letters accepted"


def test_OB15_gujarati_name(app):
    app.go_to("name")
    app.fill_name("એમ્મા", "રમેશ", "પટેલ")
    app.button("Continue").click()
    expect(app.title("interests")).to_be_visible()


# ---------- Steps 1 to 4 ----------
def test_OB16_skip_interests(app):
    app.go_to("interests")
    app.button("Skip").click()
    expect(app.title("groups")).to_be_visible()


def test_OB17_select_interests(app):
    app.go_to("interests")
    app.choice("Business").click()
    app.choice("Sports").click()
    app.button("Continue").click()
    expect(app.title("groups")).to_be_visible()


def test_OB18_skip_group_types(app):
    app.go_to("groups")
    app.button("Skip").click()
    expect(app.title("place")).to_be_visible()


def test_OB19_city_is_required(app):
    app.go_to("place")
    app.settle_place()
    if app.button("Continue").is_enabled():
        pytest.skip("A city is already saved on this account")
    expect(app.button("Continue")).to_be_disabled()


def test_OB20_city_enables_continue(app):
    app.go_to("place")
    app.pick_city("Surat")
    expect(app.button("Continue")).to_be_enabled()


def test_OB21_unknown_village(app):
    app.go_to("place")
    app.settle_place()
    search = app.village_search()
    if not search.is_visible():  # a village is already saved
        app.page.get_by_text("Change", exact=True).first.click()
    search.fill("zzzzqqqq")
    app.page.wait_for_timeout(2000)
    expect(app.page.get_by_text(re.compile("no .*(found|result|match)", re.I)).first).to_be_visible()


def test_OB22_review_shows_answers(app):
    app.go_to("name")
    app.fill_name("Emma", "Eilly", "Watson")
    app.button("Continue").click()
    app.choice("Business").wait_for()
    app.choice("Business").click()
    app.button("Continue").click()
    app.title("groups").wait_for()
    app.choice("Society").click()
    app.button("Continue").click()
    app.live_in_native()
    app.button("Continue").click()
    expect(app.title("review")).to_be_visible()
    for text in ["Emma Eilly Watson", "Business", "Society", "Sath"]:
        expect(app.page.get_by_text(text).first).to_be_visible()


def test_OB23_change_name_from_review(app):
    app.go_to("review")
    app.page.get_by_text("Change", exact=True).first.click()
    expect(app.title("name")).to_be_visible()


def test_OB24_back_arrow(app):
    app.go_to("groups")
    app.back_arrow().click()
    expect(app.title("interests")).to_be_visible()


def test_OB25_browser_back(app):
    app.go_to("groups")
    app.page.go_back()
    expect(app.title("interests")).to_be_visible()


def test_OB26_refresh_keeps_step(app):
    app.go_to("groups")
    app.page.reload()
    expect(app.title("groups")).to_be_visible()


def test_OB43_native_village_fills_city(app):
    app.go_to("place")
    app.live_in_native()
    expect(app.button("Continue")).to_be_enabled()


# ---------- Security and non-functional ----------
def test_OB27_setup_needs_login(new_app):
    app = new_app(logged_in=False)
    app.open("setup/")
    expect(app.page).to_have_url(re.compile("/login"))


def test_OB28_load_time(app):
    start = time.time()
    app.open()
    app.current_screen()
    seconds = time.time() - start
    assert seconds < 5, f"Took {seconds:.1f}s"


def test_OB29_no_console_errors(app):
    errors = []
    app.page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    app.page.on("pageerror", lambda e: errors.append(str(e)))
    app.go_to("review")
    assert not errors, "\n".join(errors)


def test_OB30_fields_have_labels(app):
    """Accessibility: screen readers need each input linked to its label."""
    app.go_to("name")
    for label in ["First name", "Surname", "Birth year"]:
        expect(app.page.get_by_label(label)).to_have_count(1)


def test_OB31_keyboard_start(app):
    app.go_to("welcome")
    app.button("Let's start").focus()
    app.page.keyboard.press("Enter")
    expect(app.title("name")).to_be_visible()


@pytest.mark.parametrize("width,height", VIEWPORTS, ids=["mobile", "tablet", "desktop"])
def test_OB32_responsive(new_app, width, height):
    app = new_app(width, height)
    for screen in ["welcome", "name", "interests", "groups", "place", "review"]:
        app.go_to(screen)
        assert not app.has_sideways_scroll(), f"Sideways scroll on {screen}"
        main = {"welcome": "Let's start", "review": "See my groups"}.get(screen, "Continue")
        app.button(main).scroll_into_view_if_needed()
        expect(app.button(main)).to_be_in_viewport()


# ---------- Finishes onboarding: run separately with  pytest -m finish ----------
@pytest.mark.finish
def test_OB33_to_OB37_finish_onboarding(app):
    page = app.page
    app.go_to("review")

    app.button("See my groups").click()                       # OB33
    expect(app.title("notify")).to_be_visible()

    app.button("Not now").click()                             # OB34
    expect(app.title("found")).to_be_visible()

    found = int(re.search(r"\d+", app.title("found").inner_text()).group())
    shown = page.get_by_role("button", name=re.compile(r"Join$")).count()
    more = page.get_by_text(re.compile(r"\d+ more on Discover"))
    if more.count():                                           # OB35
        assert shown + int(re.search(r"\d+", more.inner_text()).group()) == found

    page.get_by_text("Go to Discover").click()                 # OB36
    expect(app.title("discover")).to_be_visible()

    page.get_by_text("Feed", exact=True).click()               # OB37
    expect(app.title("feed")).to_be_visible()
    app.button("Find groups").click()
    expect(app.title("discover")).to_be_visible()
