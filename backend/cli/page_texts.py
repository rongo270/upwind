"""The page's texts (../../frontend/language/texts.js), read by Python - so the command-line script says
EXACTLY what the page says, in English or Hebrew, from the ONE place all texts live.

  page_texts("en") → {"riskHigh": "High risk", …}       (read once)
  translate(texts, key, values) → the text with every {name} filled in (like the page's translate.js)
  reason_text(texts, reason) → a reason's sentence (like the page's risk-display.js: hidesRiskyLink per level,
                               "Sender's domain:" in front of the sender-domain reasons)

Called by:  summary_text.py, ../check_email.py
Uses:       nothing of ours (reads ../../frontend/language/texts.js)
"""

import json
import re
from functools import cache
from pathlib import Path

TEXTS_JS = Path(__file__).parents[2] / "frontend" / "language" / "texts.js"
LANGUAGE_START = re.compile(r"^\s{2}(en|he):\s*\{")
TEXT_LINE = re.compile(r'^\s{4}(\w+):\s*("(?:[^"\\]|\\.)*"),?\s*(?://.*)?$')


@cache
def page_texts(language: str) -> dict:
    texts, current = {"en": {}, "he": {}}, None
    for line in TEXTS_JS.read_text("utf-8").splitlines():
        start = LANGUAGE_START.match(line)
        if start:
            current = start.group(1)
            continue
        found = TEXT_LINE.match(line)
        if current and found:
            texts[current][found.group(1)] = json.loads(found.group(2))
    return texts[language]


def translate(texts: dict, key: str, values: dict | None = None) -> str:
    text = texts.get(key, key)
    for name, value in (values or {}).items():
        text = text.replace("{" + name + "}", str(value))
    return text


def reason_text(texts: dict, reason: dict) -> str:
    values = reason.get("values", {})
    key = "reason" + capital(reason["code"])
    if reason["code"] == "hidesRiskyLink":
        key += capital(values.get("level", ""))
    text = translate(texts, key, values)
    if reason.get("about") == "senderDomain":
        text = translate(texts, "aboutSenderDomain") + " " + text
    return text


def capital(text: str) -> str:
    return text[:1].upper() + text[1:]
