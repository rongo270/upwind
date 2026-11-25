"""Check: tricks INSIDE the words of the text (not phrases).

  strong  brandWordLookAlike       a word mixes alphabets to look like a brand: "PаyPal" (Cyrillic а)
  medium  mixedAlphabetWord        a word mixes look-alike alphabets: "Pаssword" (Latin + Cyrillic)
  medium  hiddenCharactersInWords  an invisible character INSIDE a word: "pass<zero-width space>word"
                                   (so filters looking for "password" don't see it)
Only alphabets whose letters look alike count (Latin, Cyrillic, Greek, Armenian, Cherokee):
a Hebrew prefix on an English word ("בGmail") or Chinese next to English is normal writing.
The invisible characters newsletters put BETWEEN words, and emoji joiners, are normal too.
Words inside web addresses are skipped — "аpple.com" is the link checks' job (it shows in the Links tab).

  check_text_tricks(pieces, context) → (findings, highlights)

Called by:  score_content.py
Uses:       ../risk_common/alphabets.py, ../risk_common/look_alike_letters.py, ../risk_common/risk_levels.py,
            ../risk_common/hidden_characters.py, content_text.py
"""

import re

from content_risk.content_text import example_text
from risk_common.alphabets import look_alike_mix, nice_list
from risk_common.hidden_characters import INVISIBLE
from risk_common.look_alike_letters import skeleton
from risk_common.risk_levels import finding

WORD = re.compile(r"\w+")
SHORTEST_WORD = 3


def check_text_tricks(pieces, context) -> tuple[list, list]:
    found, highlights = {}, []
    for piece in pieces:
        original = piece.clean.original
        for match in WORD.finditer(original):
            word = match.group()
            if word.isascii() or len(word) < SHORTEST_WORD or piece.clean.in_link(match.start()):
                continue
            alphabets = look_alike_mix(word)                      # → ../risk_common/alphabets.py
            if not alphabets:
                continue
            brand = brand_looked_like(word, context.brands)
            if brand:
                item = finding("brandWordLookAlike", "strong", word=word, brand=brand["name"])
            else:
                item = finding("mixedAlphabetWord", "medium", word=word, alphabets=nice_list(alphabets))
            found.setdefault(item["code"], item)
            if piece.shown:
                highlights.append(piece.highlight(match.start(), match.end(), item["strength"], item["code"]))

        for spot in piece.clean.hidden:
            if piece.clean.in_link(spot):
                continue
            start, end = word_around(original, spot)
            item = finding("hiddenCharactersInWords", "medium", word=example_text(original[start:end]))
            found.setdefault(item["code"], item)
            if piece.shown:
                highlights.append(piece.highlight(start, end, "medium", item["code"]))
    return list(found.values()), highlights


def brand_looked_like(word: str, brands: list[dict]) -> dict | None:
    shape = skeleton(word)
    for brand in brands:
        if any(skeleton(brand_word) == shape for brand_word in brand["words"]):
            return brand
    return None


def word_around(text: str, spot: int) -> tuple[int, int]:
    """The whole word an invisible character sits in (the word may hide more than one)."""
    start, end = spot, spot + 1
    while start > 0 and (text[start - 1].isalnum() or text[start - 1] in INVISIBLE):
        start -= 1
    while end < len(text) and (text[end].isalnum() or text[end] in INVISIBLE):
        end += 1
    return start, end
