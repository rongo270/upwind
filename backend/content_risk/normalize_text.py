"""Turns a text into ONE simple form before phrases are searched — so tricks can't hide words.

  normalize(original) → CleanText
     .text     the simple form:
               - lower-case, one form for look-alike forms of a letter (NFKC: "ｖｅｒｉｆｙ" → "verify")
               - invisible characters removed ("pass<zero-width space>word" → "password")
               - Hebrew vowel marks (niqqud) and accents written apart removed ("סִיסְמָה" → "סיסמה")
               - Hebrew ״ ׳ and curly quotes → plain " '
               - every run of spaces / line breaks → one space
               - web addresses blanked out (their words are the link checks' job: "verify-account.example")
               - lines quoted from an earlier email ("> …") skipped
               - letters written with spaces between them joined back ("v e r i f y" → "verify")
     .origin   origin[i] = where text[i] came from in the original — to show and mark the REAL words
     .hidden   places in the original where a trick invisible character sits INSIDE a word
     .links    where the web addresses are in the original — their words are the link checks' job
     .in_link(i)  is place i of the original inside a web address?
     .utf16(i) the same place counted the way the page (JavaScript) counts — emoji count twice there

Called by:  content_text.py
Uses:       ../risk_common/hidden_characters.py, ../link_finding/find_links_in_text.py (find_link_positions)
"""

import bisect
import re
import unicodedata
from dataclasses import dataclass, field

from link_finding.find_links_in_text import find_link_positions
from risk_common.hidden_characters import INVISIBLE, TRICKS

QUOTE_MARKS = {chr(0x05F4): '"', chr(0x05F3): "'", chr(0x2018): "'", chr(0x2019): "'",
               chr(0x201C): '"', chr(0x201D): '"'}
SPACED_LETTERS = re.compile(r"(?<!\w)(?:[^\W\d_] ){3,}[^\W\d_](?!\w)")
QUOTE_BOUNDARY = "."          # a skipped quoted line still ends a sentence: phrases never join across it
MOST_REMEMBERED_FORMS = 20_000


@dataclass
class CleanText:
    original: str
    text: str = ""
    origin: list = field(default_factory=list)
    hidden: list = field(default_factory=list)
    astral: list = field(default_factory=list)   # places of characters JavaScript counts twice (emoji …)
    links: list = field(default_factory=list)    # [(start, end)] of web addresses in the original

    def original_span(self, start: int, end: int) -> tuple[int, int]:
        """From a place in .text back to the same words in the original."""
        return self.origin[start], self.origin[end - 1] + 1

    def utf16(self, index: int) -> int:
        return index + bisect.bisect_left(self.astral, index)

    def in_link(self, index: int) -> bool:
        at = bisect.bisect_right(self.links, (index, float("inf"))) - 1
        return at >= 0 and self.links[at][0] <= index < self.links[at][1]


def normalize(original: str) -> CleanText:
    clean = CleanText(original)
    out, origin = [], []
    links = find_link_positions(original)       # → ../link_finding/find_links_in_text.py
    clean.links = [(start, end) for start, end, _link in links]
    next_link, skip_until, at_line_start = 0, -1, True

    for i, ch in enumerate(original):
        if ord(ch) > 0xFFFF:
            clean.astral.append(i)
        if i < skip_until:
            continue
        if at_line_start:
            if is_quoted_line(original, i):
                line_end = original.find("\n", i)
                skip_until = len(original) if line_end < 0 else line_end + 1
                out.append(QUOTE_BOUNDARY)
                origin.append(i)
                continue
            at_line_start = False
        while next_link < len(links) and links[next_link][0] < i:
            next_link += 1
        if next_link < len(links) and links[next_link][0] == i:
            skip_until = links[next_link][1]
            add_space(out, origin, i)
            continue
        if ch == "\n":
            at_line_start = True
        if ch in TRICKS and 0 < i < len(original) - 1 and original[i - 1].isalpha() and original[i + 1].isalpha():
            clean.hidden.append(i)
        for piece in simple_form(ch):
            if piece == " ":
                add_space(out, origin, i)
            else:
                out.append(piece)
                origin.append(i)

    clean.text, clean.origin = join_spaced_letters("".join(out), origin)
    return clean


def is_quoted_line(text: str, start: int) -> bool:
    position = start
    while position < len(text) and text[position] in " \t":
        position += 1
    return position < len(text) and text[position] == ">"


def add_space(out: list, origin: list, index: int):
    if out and out[-1] != " ":
        out.append(" ")
        origin.append(index)


_forms = {}


def simple_form(ch: str) -> str:
    form = _forms.get(ch)
    if form is not None:
        return form
    if ch in INVISIBLE:
        form = ""
    elif ch in QUOTE_MARKS:
        form = QUOTE_MARKS[ch]
    elif ch.isspace():
        form = " "
    elif unicodedata.category(ch) == "Mn":          # niqqud, accents written apart
        form = ""
    else:
        form = "".join(c for c in unicodedata.normalize("NFKC", ch).casefold() if unicodedata.category(c) != "Mn")
    if len(_forms) < MOST_REMEMBERED_FORMS:
        _forms[ch] = form
    return form


def join_spaced_letters(text: str, origin: list) -> tuple[str, list]:
    """"v e r i f y" → "verify" (4 or more single letters, one space apart)."""
    runs = list(SPACED_LETTERS.finditer(text))
    if not runs:
        return text, origin
    drop = set()
    for run in runs:
        drop.update(position for position in range(run.start(), run.end()) if text[position] == " ")
    kept = [position for position in range(len(text)) if position not in drop]
    return "".join(text[position] for position in kept), [origin[position] for position in kept]
