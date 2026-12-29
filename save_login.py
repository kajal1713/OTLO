"""Run this once. You log in with Google by hand; the session is saved to auth.json."""
import os
import shutil
import subprocess
import sys
import tempfile
import time

from playwright.sync_api import sync_playwright

LOGIN_URL = "https://alpha.whiteorangesoftware.com/otlo/login/"
PORT = 9222


def find_chrome():
    candidates = [
        os.environ.get("CHROME_PATH"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        shutil.which("google-chrome"),
    ]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    sys.exit("Chrome not found. Set CHROME_PATH to your chrome.exe and run again.")


# A separate, empty Chrome profile, so your personal Chrome data is not touched.
profile = tempfile.mkdtemp(prefix="otlo-login-")
chrome = subprocess.Popen([
    find_chrome(), f"--remote-debugging-port={PORT}", f"--user-data-dir={profile}",
    "--no-first-run", "--no-default-browser-check", LOGIN_URL,
])
try:
    input("Log in with your TEST Google account. When OTLO's Welcome screen shows, press Enter here... ")
    time.sleep(1)
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{PORT}")
        browser.contexts[0].storage_state(path="auth.json", indexed_db=True)
    print("Saved auth.json. Keep it private: it is your login session.")
finally:
    chrome.terminate()
