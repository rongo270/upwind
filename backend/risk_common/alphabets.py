"""Which ALPHABET is each letter in — and is mixing alphabets a trick?

A letter's alphabet comes from Python's built-in unicodedata:
  unicodedata.name("а") → "CYRILLIC SMALL LETTER A" → the first word is the alphabet.
Allowed mixes (the same as Chrome): Latin with Chinese / Japanese / Korean, and those together.

  alphabets_in("pаypal")        → {"LATIN", "CYRILLIC"}
  is_allowed_mix({...})          → False for Latin + Cyrillic
  look_alike_mix("Pаssword")     → {"LATIN", "CYRILLIC"} — for words in a TEXT: only alphabets whose letters
                                   look alike count, so "בGmail" (Hebrew prefix) or "iPhone手机" is normal writing
  host_alphabet_findings(host, parts) → for a web address:
      pаypal.com   Latin + Cyrillic in one name                         → mixedAlphabets (strong)
      аррӏе.com    all Cyrillic, looks exactly like "apple", English ending → wholeNameLookAlike (strong)
      пример.рф    one other alphabet — a real site                      → otherAlphabet (weak)

Called by:  ../link_risk/check_alphabets.py, ../sender_risk/check_sender_domain.py (host_alphabet_findings),
            ../sender_risk/check_display_name.py (alphabets_in, is_allowed_mix),
            ../content_risk/check_text_tricks.py (look_alike_mix)
Uses:       look_alike_letters.py, risk_levels.py
"""

import unicodedata

from risk_common.look_alike_letters import skeleton
from risk_common.risk_levels import finding

EAST_ASIAN = {"CJK", "HIRAGANA", "KATAKANA", "HANGUL", "BOPOMOFO"}
LOOK_ALIKE_ALPHABETS = {"LATIN", "CYRILLIC", "GREEK", "ARMENIAN", "CHEROKEE"}


def alphabets_in(text: str) -> set[str]:
    found = set()
    for character in text:
        if character.isalpha():
            found.add(unicodedata.name(character, "UNKNOWN").split(" ")[0])
    return found


def look_alike_mix(word: str) -> set[str]:
    """The look-alike alphabets in one word — 2 or more means a disguised word."""
    found = alphabets_in(word) & LOOK_ALIKE_ALPHABETS
    return found if len(found) > 1 else set()


def is_allowed_mix(alphabets: set[str]) -> bool:
    if len(alphabets) <= 1:
        return True
    return bool(alphabets & EAST_ASIAN) and alphabets - EAST_ASIAN <= {"LATIN"}


def nice(alphabet: str) -> str:
    return "Chinese" if alphabet == "CJK" else alphabet.title()


def nice_list(alphabets: set[str]) -> str:
    return " + ".join(nice(alphabet) for alphabet in sorted(alphabets))


def host_alphabet_findings(host: str, parts) -> list[dict]:
    all_alphabets = set()
    for label in host.split("."):
        alphabets = alphabets_in(label)
        all_alphabets |= alphabets
        if not is_allowed_mix(alphabets):
            return [finding("mixedAlphabets", "strong", name=label, alphabets=nice_list(alphabets))]

    other = all_alphabets - {"LATIN"}
    if not other:
        return []

    name = parts.readable_name
    looks_like = skeleton(name)
    ending_is_english = parts.ending.isascii() and not parts.ending.startswith("xn--")
    if ending_is_english and "LATIN" not in alphabets_in(name) and looks_like.isascii() and looks_like.replace("-", "").isalpha():
        return [finding("wholeNameLookAlike", "strong", name=name, looksLike=looks_like)]
    return [finding("otherAlphabet", "weak", alphabet=", ".join(nice(a) for a in sorted(other)))]
