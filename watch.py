import json
import os
import re
import smtplib
import ssl
 
from email.message import EmailMessage
from pathlib import Path
 
import requests
from bs4 import BeautifulSoup
 
 
URL = "https://dab-lejerbo.dk/boligsoegende/tidsbegraensede-boliger/"
STATE = Path("listings.json")
 
HEADERS = {
    "User-Agent": "Mozilla/5.0 ApartmentWatch/1.0"
}
 
 
def listings():
    response = requests.get(
        URL,
        headers=HEADERS,
        timeout=30
    )
    response.raise_for_status()
 
    soup = BeautifulSoup(response.text, "html.parser")
    print("HTTP status:", response.status_code)
    print("Page title:", soup.title.get_text(strip=True) if soup.title else "None")
    print("Page text preview:")
    print(soup.get_text(" ", strip=True)[:3000])
 
    main = soup.find("main") or soup
 
    text = main.get_text("\n", strip=True)
 
    lines = [
        re.sub(r"\s+", " ", line).strip()
        for line in text.splitlines()
        if line.strip()
    ]
 
    postcode = re.compile(
        r"\b\d{4}\s+[A-Za-zÆØÅæøå][\wÆØÅæøå -]+"
    )
 
    street = re.compile(
        r"\b[\wÆØÅæøå-]+(?:vej|gade|parken|vænget|all[eé]|stræde|boulevard|toften|haven|stien|plads|torv)\b",
        re.I
    )
 
    number = re.compile(
        r"\b\d+[A-Za-z]?(?:\s*(?:st|[0-9]+)\.?\s*(?:tv|th))?\b",
        re.I
    )
 
    found = {}
 
    for i, line in enumerate(lines):
 
        if not (
            street.search(line)
            and number.search(line)
        ):
            continue
 
        nearby = " ".join(lines[i:i + 4])
 
        if not postcode.search(nearby):
            continue
 
        key = re.sub(
            r"\s+",
            " ",
            nearby.split("Husleje")[0]
        ).strip().lower()
 
        if len(key) > 160:
            continue
 
        details = " | ".join(lines[i:i + 12])[:700]
 
        found[key] = details
 
    if not found:
        raise RuntimeError(
            "No apartment addresses parsed. "
            "Check website layout."
        )
 
    return found
 
 
def notify(new):
 
    user = os.environ["GMAIL_USER"]
    password = os.environ["GMAIL_APP_PASSWORD"]
    recipient = os.environ["ALERT_EMAIL"]
 
    msg = EmailMessage()
 
    msg["Subject"] = (
        f"DAB-Lejerbo: {len(new)} new apartment listing(s)"
    )
 
    msg["From"] = user
    msg["To"] = recipient
 
    msg.set_content(
        "New apartments detected:\n\n"
        + "\n\n".join(new.values())
        + "\n\nWebsite: "
        + URL
    )
 
    context = ssl.create_default_context()
 
    with smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465,
        context=context,
        timeout=30
    ) as smtp:
 
        smtp.login(user, password)
        smtp.send_message(msg)
 
 
def main():
 
    current = listings()
 
    if STATE.exists():
 
        old = json.loads(
            STATE.read_text(encoding="utf-8")
        )
 
        new = {
            key: value
            for key, value in current.items()
            if key not in old
        }
 
        if new:
 
            notify(new)
 
            print(
                f"Email sent for {len(new)} new listings"
            )
 
        else:
            print("No new apartment listings")
 
    else:
 
        print(
            f"Baseline initialized with "
            f"{len(current)} listings"
        )
 
        print("No email sent on first run")
 
    STATE.write_text(
        json.dumps(
            current,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )
 
 
if __name__ == "__main__":
    main()
