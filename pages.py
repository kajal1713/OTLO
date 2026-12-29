"""All screen texts and locators live here. If the app changes, fix it only here."""
import re

from playwright.sync_api import TimeoutError

SCREENS = [  # order of the flow
    ("welcome", "Welcome to Otlo"),
    ("name", "Your name"),
    ("interests", "What interests you?"),
    ("groups", "Which groups would you join?"),
    ("place", "Your native place and home"),
    ("review", "Review and privacy"),
    ("notify", "Get updates that matter"),
    ("found", re.compile(r"We found \d+ groups? for you")),
    ("discover", "Discover communities"),
    ("feed", "Not in any group yet"),
]
ORDER = [key for key, _ in SCREENS]


class Otlo:
    def __init__(self, page, base_url):
        self.page = page
        self.base_url = base_url

    # ---- locators ----
    def title(self, key):
        return self.page.get_by_text(dict(SCREENS)[key], exact=True).first

    def button(self, name):
        return self.page.get_by_role("button", name=name, exact=True)

    def field(self, label):
        return self.page.locator(f'xpath=//*[starts-with(normalize-space(text()),"{label}")]/following::input[1]').first

    def choice(self, text):
        """A chip or card such as Female, Business, India."""
        return self.page.get_by_text(text, exact=True).first

    def back_arrow(self):
        return self.page.locator("button:has(svg), a:has(svg)").first

    # ---- navigation ----
    def open(self, path="setup/"):
        self.page.goto(self.base_url + path)
        self.skip_intro(path)

    def skip_intro(self, path):
        """A fresh browser may show an intro ("Step 1 of 5") before setup. Skip it."""
        next_button = self.button("Next")
        first_thing = next_button
        for key in ORDER:
            first_thing = first_thing.or_(self.title(key))
        try:
            first_thing.first.wait_for(state="visible")
        except TimeoutError:
            return  # for example, the login page
        if next_button.is_visible():
            self.button("Skip").click()
            next_button.wait_for(state="hidden")
            self.page.goto(self.base_url + path)

    def current_screen(self):
        any_title = self.title(ORDER[0])
        for key in ORDER[1:]:
            any_title = any_title.or_(self.title(key))
        any_title.first.wait_for(state="visible")
        for key in ORDER:
            if self.title(key).is_visible():
                return key

    def fill_name(self, first="Emma", middle="Eilly", last="Watson"):
        self.field("First name").fill(first)
        self.field("Father's or husband's name").fill(middle)
        self.field("Surname").fill(last)
        self.confirm_age()

    def confirm_age(self):
        """Tick 'I confirm I am 18 or over' (only if it is not already ticked)."""
        text = self.page.get_by_text(re.compile("18 or over"))
        if not text.count():
            return  # this account is not asked
        boxes = self.page.get_by_role("checkbox")
        if boxes.count() and boxes.first.is_checked():
            return
        text.first.click()

    # ---- Step 3: native village and city ----
    NATIVE = "I still live in my native village"

    def village_search(self):
        return self.page.get_by_placeholder("Search your village")

    def settle_place(self):
        """Give saved answers a moment to load before reading the screen."""
        self.title("place").wait_for()
        self.page.wait_for_timeout(1000)

    def open_village_search(self):
        self.settle_place()
        if not self.village_search().is_visible():  # a village is already saved
            self.page.get_by_text("Change", exact=True).first.click()
        return self.village_search()

    def choose_village(self, name="Sath", district="Anand"):
        """Type the village, then pick the result that shows the same district."""
        box = self.open_village_search()
        box.fill("")
        box.press_sequentially(name, delay=150)
        result = self.page.locator("button, [role=option], li").filter(has_text=name).filter(has_text=district)
        try:
            result.first.click()
        except TimeoutError:
            self.save_details("village result not found")
            raise

    def save_details(self, note):
        with open("page_details.txt", "a", encoding="utf-8") as f:
            f.write(f"\n===== {note} =====\n" + self.page.locator("body").aria_snapshot() + "\n")

    def native_is_ticked(self):
        return self.page.get_by_text(self.NATIVE, exact=True).count() > 1  # City card repeats the text

    def live_in_native(self, name="Sath", district="Anand"):
        """Search and select the village, then tick 'I still live in my native village'."""
        self.choose_village(name, district)
        label = self.page.get_by_text(self.NATIVE, exact=True).first
        label.wait_for()
        if not self.native_is_ticked():
            label.click()

    def pick_city(self, city="Surat", name="Sath", district="Anand"):
        """Search and select the village, leave the box unticked, choose a city in India."""
        self.choose_village(name, district)
        self.page.wait_for_timeout(500)
        if self.native_is_ticked():
            self.page.get_by_text(self.NATIVE, exact=True).first.click()
        self.choice("India").click()
        chip = self.button(city)
        if not chip.is_visible():  # a city is already chosen
            self.page.get_by_text("Change", exact=True).last.click()
        chip.click()

    def next_from(self, screen):
        if screen == "welcome":
            self.button("Let's start").click()
        elif screen == "name":
            self.fill_name()
            self.button("Continue").click()
        elif screen in ("interests", "groups"):
            self.button("Skip").click()
        elif screen == "place":
            self.live_in_native()
            self.button("Continue").click()
        else:
            raise AssertionError(f"Helper does not move past '{screen}'")
        self.title(screen).wait_for(state="hidden")

    def go_to(self, target):
        """Open setup and walk to a screen. Never presses 'See my groups'."""
        self.open()
        for _ in range(12):
            here = self.current_screen()
            if here == target:
                return
            if ORDER.index(here) > ORDER.index("review"):
                raise AssertionError("This account has already finished onboarding. Use a new test account.")
            if ORDER.index(here) < ORDER.index(target):
                self.next_from(here)
            else:  # the app resumed further ahead
                self.back_arrow().click()
                self.title(here).wait_for(state="hidden")
        raise AssertionError(f"Could not reach screen '{target}'")

    def has_sideways_scroll(self):
        return self.page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
