"""Reads the email's headers: the main ones, all of them, and the SPF/DKIM/DMARC results.

Returns:
  {"main": [{"name": "From", "value": ...}, ...],   - only the important ones that exist
   "all":  [{"name": ..., "value": ...}, ...],      - every header, top to bottom
   "auth": {"spf": "pass", "dkim": None, "dmarc": "fail"}}
"""

from email_parsing.auth_results import read_auth_results
from email_parsing.decode_header_value import decode_header_value
from email_parsing.decode_text import clean_text
from email_parsing.limits import MAX_HEADERS

MAIN_HEADERS = ["From", "Reply-To", "Return-Path", "Sender", "To", "Cc", "Subject", "Date"]


def read_headers(message, warnings) -> dict:
    all_headers = []
    for number, (name, raw_value) in enumerate(message.raw_items()):
        if number >= MAX_HEADERS:
            warnings.add("tooManyHeaders")
            break
        all_headers.append({
            "name": clean_text(str(name)).strip(),
            "value": decode_header_value(raw_value, warnings),
        })

    return {
        "main": pick_main_headers(all_headers),
        "all": all_headers,
        "auth": read_auth_results(all_headers),
    }


def empty_headers() -> dict:
    return {"main": [], "all": [], "auth": read_auth_results([])}


def pick_main_headers(all_headers: list[dict]) -> list[dict]:
    main = []
    for wanted in MAIN_HEADERS:
        found = next((h for h in all_headers if h["name"].lower() == wanted.lower()), None)
        if found:
            main.append({"name": wanted, "value": found["value"]})
    return main
