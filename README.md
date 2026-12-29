# OTLO onboarding tests (Playwright + Python)

## One-time setup
1. Install Python 3.10 or newer (tick "Add Python to PATH") and Google Chrome.
2. Open a terminal in this folder and run:

       pip install -r requirements.txt
       playwright install chromium

3. Save your login (you sign in with Google by hand):

       python save_login.py

## Run
    pytest -k OB01          # one test first
    pytest                  # all tests that do not finish onboarding
    pytest -m finish        # LAST: finishes onboarding on the test account

Open `report.html` for results. `screenshots/` holds the last screen of each test.
Copy each result into the "Onboarding v2" sheet using the OB number.

## Important
- Use a NEW test account that has not completed onboarding.
- After `pytest -m finish`, the other tests need a new account (or ask a developer to reset it).
- Never share auth.json. If tests land on the login page, run save_login.py again.

## Files
- pages.py: screen texts and locators (fix locators here)
- test_onboarding.py: the test cases, named by OB number
- conftest.py: browser and login setup

## Hello, Viral Here.