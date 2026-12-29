"""Opens a test Chrome window. Log in there once and LEAVE IT OPEN while tests run."""
import os
import shutil
import subprocess
import sys

LOGIN_URL = "https://alpha.whiteorangesoftware.com/otlo/login/"
PORT = 9222
# A separate Chrome profile kept inside this folder. Your personal Chrome is not touched.
PROFILE = os.path.abspath("otlo-profile")

candidates = [
    os.environ.get("CHROME_PATH"),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    shutil.which("google-chrome"),
]
chrome = next((c for c in candidates if c and os.path.exists(c)), None)
if not chrome:
    sys.exit("Chrome not found. Set CHROME_PATH to your chrome.exe and run again.")

subprocess.Popen([chrome, f"--remote-debugging-port={PORT}", f"--user-data-dir={PROFILE}",
                  "--no-first-run", "--no-default-browser-check", LOGIN_URL])
print("Log in with your TEST account until you see 'Let's start'.")
print("Keep that Chrome window open, then run: python -m pytest -k OB01")
