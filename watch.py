import json, os, re, smtplib, ssl
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

URL = "https://dab-lejerbo.dk/boligsoegende/tidsbegraensede-boliger/"
STATE = Path("listings.json")
HEADERS = {"User-Agent": "ApartmentWatch/1.0 (personal change monitor)"}

def listings():
    response = requests.get(URL, headers=HEADERS, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    main = soup.find("main") or soup
    # Apartment addresses are the stable keys, not the changing rent or dates.
    # Extract lines with Danish street address + house number and postal town.
    text = main.get_text("\n", strip=True)
    lines = [re.sub(r"\s+", " ", s).strip() for s in text.splitlines() if s.strip()]
    postcode = re.compile(r"\b\d{4}\s+[A-Za-zÆØÅæøå][\wÆØÅæøå -]+")
     street = re.compile(
    r"\b[\wÆØÅæøå-]+(?:vej|gade|parken|vænget|all[eé]|stræde|boulevard|toften|haven|stien|plads|torv)\b",
    re.I
)
    number = re.compile(r"\b\d+[A-Za-z]?(?:\s*(?:st|[0-9]+)\.?\s*(?:tv|th))?\b", re.I)
    found = {}
    for i, line in enumerate(lines):
        if not (street.search(line) and number.search(line)):
            continue
        near = " ".join(lines[i:i+3])
        if not postcode.search(near):
            continue
        key = re.sub(r"\s+", " ", near.split("Husleje")[0]).strip().lower()
        if len(key) > 160: continue
        details = " | ".join(lines[i:i+12])[:700]
        found[key] = details
    if not found:
        raise RuntimeError("No apartment addresses parsed. Page layout may have changed; state preserved.")
    return found

def notify(new):
    user, password, recipient = (os.environ[k] for k in ("GMAIL_USER", "GMAIL_APP_PASSWORD", "ALERT_EMAIL"))
    msg = EmailMessage()
    msg["Subject"] = f"DAB-Lejerbo: {len(new)} new apartment listing(s)"
    msg["From"] = user
    msg["To"] = recipient
    msg.set_content("Newly detected apartments:\n\n" + "\n\n".join(new.values()) + "\n\nSource: " + URL)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=30) as smtp:
        smtp.login(user, password)
        smtp.send_message(msg)

def main():
    current = listings()
    if STATE.exists():
        old = json.loads(STATE.read_text())
        new = {k:v for k,v in current.items() if k not in old}
        if new:
            notify(new) # Never advance state if email fails.
            print(f"Sent alert for {len(new)} new listings")
        else:
            print("No new listings")
    else:
        print(f"Baseline initialized with {len(current)} listings; no initial email")
    STATE.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n")

if __name__ == "__main__": main()
