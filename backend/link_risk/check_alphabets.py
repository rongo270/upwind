"""Check: letters from DIFFERENT alphabets in one name — a classic look-alike trick.

  pаypal.com   Latin + Cyrillic "а" in one name                        → mixedAlphabets (strong)
  аррӏе.com    all Cyrillic, but looks exactly like "apple", English ending → wholeNameLookAlike (strong)
  пример.рф, דוגמה.ישראל   one other alphabet — real sites                → otherAlphabet (weak)

A letter's alphabet comes from Python's built-in unicodedata: unicodedata.name("а") is
"CYRILLIC SMALL LETTER A" → the first word is the alphabet.
Allowed mixes (the same as Chrome): Latin with Chinese / Japanese / Korean, and those together.

Called by:  score_links.py
Uses:       owner_domain.py, look_alike_letters.py
"""

import unicodedata

from link_risk.look_alike_letters import skeleton
from link_risk.owner_domain import owner_parts
from link_risk.risk_levels import finding

EAST_ASIAN = {"CJK", "HIRAGANA", "KATAKANA", "HANGUL", "BOPOMOFO"}


def check_alphabets(link: dict, context) -> list[dict]:
    host = link.get("host") or ""
    parts = owner_parts(link.get("hostAscii"))
    if not parts:
        return []

    all_alphabets = set()
    for label in host.split("."):
        alphabets = alphabets_in(label)
        all_alphabets |= alphabets
        if len(alphabets) > 1 and not is_allowed_mix(alphabets):
            return [finding("mixedAlphabets", "strong", name=label, alphabets=" + ".join(nice(a) for a in sorted(alphabets)))]

    other = all_alphabets - {"LATIN"}
    if not other:
        return []

    name = parts.readable_name
    looks_like = skeleton(name)
    ending_is_english = parts.ending.isascii() and not parts.ending.startswith("xn--")
    if ending_is_english and "LATIN" not in alphabets_in(name) and looks_like.isascii() and looks_like.replace("-", "").isalpha():
        return [finding("wholeNameLookAlike", "strong", name=name, looksLike=looks_like)]
    return [finding("otherAlphabet", "weak", alphabet=", ".join(nice(a) for a in sorted(other)))]


def alphabets_in(text: str) -> set[str]:
    found = set()
    for character in text:
        if character.isalpha():
            found.add(unicodedata.name(character, "UNKNOWN").split(" ")[0])
    return found


def is_allowed_mix(alphabets: set[str]) -> bool:
    return bool(alphabets & EAST_ASIAN) and alphabets - EAST_ASIAN <= {"LATIN"}


def nice(alphabet: str) -> str:
    return "Chinese" if alphabet == "CJK" else alphabet.title()
