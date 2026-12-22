import json
import os
import re
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

URL = "https://dab-lejerbo.dk/boligsoegende/tidsbegraensede-boliger/"
STATE = Path("listings.json")
DIAG = Path("diagnostics")


def get_listings():
    DIAG.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(locale="da-DK", viewport={"width": 1440, "height": 1000})
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(8000)
        # Save evidence if the site does not expose listings to automation.
        html = page.content()
        (DIAG / "page.html").write_text(html, encoding="utf-8")
        page.screenshot(path=str(DIAG / "page.png"), full_page=True)
        print("Rendered page title:", page.title())
        browser.close()

    soup = BeautifulSoup(html, "html.parser")
    for el in soup(["script", "style", "nav", "footer", "header"]):
        el.decompose()
    content = soup.find("main") or soup
    lines = [re.sub(r"\s+", " ", s).strip() for s in content.get_text("\n", strip=True).splitlines()]
    lines = [s for s in lines if s]
    print("Rendered content preview:", " | ".join(lines[:35])[:1200])

    # Candidate address line, followed by postcode/town within next four lines.
    # A stable address includes street, number, floor/side when published, and postcode.
    street = re.compile(r"[A-Za-zÆØÅæøå0-9 .'-]+(?:vej|gade|parken|vænget|all[eé]|stræde|boulevard|toften|haven|stien|plads|torv)\s+\d+[A-Za-z]?(?:[ .0-9]*(?:tv|th))?", re.I)
    postal = re.compile(r"\b\d{4}\s+[A-Za-zÆØÅæøå][A-Za-zÆØÅæøå -]+")
    found = {}
    for i, line in enumerate(lines):
        address = street.search(line)
        if not address:
            continue
        context = " ".join(lines[i:i+5])
        town = postal.search(context)
        if not town:
            continue
        key = re.sub(r"\s+", " ", (address.group(0) + " " + town.group(0)).lower()).strip()
        found[key] = " | ".join(lines[i:i+12])[:700]
    if not found:
        raise RuntimeError("No apartment listings extracted from rendered page. Download page-diagnostics artifact and inspect page.png and page.html.")
    print("Extracted listing candidates:", len(found))
    for key in list(found)[:5]:
        print("Candidate:", key)
    return found


def send_alert(new):
    user = os.environ["GMAIL_USER"]
    password = os.environ["GMAIL_APP_PASSWORD"]
    recipient = os.environ["ALERT_EMAIL"]
    msg = EmailMessage()
    msg["From"] = user
    msg["To"] = recipient
    msg["Subject"] = f"DAB-Lejerbo: {len(new)} new listing(s)"
    msg.set_content("Newly detected listing candidates:\n\n" + "\n\n".join(new.values()) + "\n\n" + URL)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context()) as smtp:
        smtp.login(user, password)
        smtp.send_message(msg)


def main():
    current = get_listings()
    if not STATE.exists():
        print("First run: baseline only; no alert sent")
        seen = {}
    else:
        seen = json.loads(STATE.read_text(encoding="utf-8"))
    new = {key: value for key, value in current.items() if key not in seen}
    if STATE.exists() and new:
        send_alert(new)
        print("Email sent for", len(new), "new listing candidates")
    else:
        print("No alert")
    # Retain all previously seen addresses to avoid re-alerting when listings reappear.
    seen.update(current)
    STATE.write_text(json.dumps(seen, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    if os.environ.get("TEST_EMAIL") == "1":
        send_alert({
            "test-apartment": "TEST ONLY - Gmail notification is working!"
        })
    else:
        main()
