"""Turns look-alike characters into the letters they imitate — the "skeleton" of a name.

Two names that LOOK the same get the same skeleton (Unicode's official method, UTS #39):
  skeleton("pаypal")      == skeleton("paypal")       Cyrillic "а" → a
  skeleton("paypa1")      == skeleton("paypal")       digit 1 → l
  skeleton("rnicrosoft")  == skeleton("microsoft")    "rn" ↔ "m"
  skeleton("g00gle")      == skeleton("google")       0 → o
For DISPLAY NAMES capitals matter: "PayPaI" with a capital i looks like "PayPal". So
skeleton(text, keep_case=True) undoes look-alikes BEFORE lower-casing (the table maps I → l).
(Web addresses are always lower-case, so for them the default is right.)

Data: data/confusables.txt — Unicode's official look-alike table (version 18.0.0, Aug 2026).
Plus a few "hacker spelling" digits the table doesn't have: 3→e 4→a 5→s 7→t.

Called by:  brand_match.py, alphabets.py, ../sender_risk/check_display_name.py (keep_case),
            ../sender_risk/check_reply_paths.py
Uses:       Python's built-in unicodedata, risk_lists.py
"""

import unicodedata
from functools import cache, lru_cache

from risk_common.risk_lists import COMMON_DATA

HACKER_DIGITS = {"3": "e", "4": "a", "5": "s", "7": "t"}


@cache
def look_alike_table() -> dict[str, str]:
    """Each line:  0430 ;	0061 ;	MA	# ( а → a ) CYRILLIC SMALL LETTER A → LATIN SMALL LETTER A"""
    table = {}
    for line in (COMMON_DATA / "confusables.txt").read_text("utf-8-sig").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        fields = [field.strip() for field in line.split(";")]
        if len(fields) < 2:
            continue
        try:
            source = "".join(chr(int(code, 16)) for code in fields[0].split())
            target = "".join(chr(int(code, 16)) for code in fields[1].split())
        except ValueError:
            continue
        if len(source) == 1:
            table[source] = target
    return table


@lru_cache(maxsize=50_000)
def skeleton(text: str, keep_case: bool = False) -> str:
    table = look_alike_table()
    text = unicodedata.normalize("NFD", text if keep_case else text.casefold())
    mapped = "".join(HACKER_DIGITS.get(ch) or table.get(ch, ch) for ch in text)
    return unicodedata.normalize("NFD", mapped).casefold()
