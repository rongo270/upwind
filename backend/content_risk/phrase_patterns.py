"""Reads the phrase lists (data/phrases_en.txt, data/phrases_he.txt) and turns each line into a search pattern.

How a line is written:
    verify|confirm ~ your ~ account|password
      |   "or"
      ~   up to 3 other words in between - never across the end of a sentence (. ! ?)
      *   any ending: suspend* = suspend, suspended, suspension
      =   (before a Hebrew word) exactly this word, no prefix letters: "=אמת את" ("האמת" is "the truth")
    Words without ~ between them must stand right next to each other: "log in".
    A section header [asksForLogin] says which KIND the lines below it are.
English words: every letter also matches its look-alikes, so "acc0unt", "pаssword" (Cyrillic а),
  "p@ssword", "confirrn" are found. Whole words only: "urgent" is not found inside "insurgent".
Hebrew words: may start with up to 3 of the letters ו ה ב כ ל מ ש  ("והחשבון", "בחשבון", "לחשבון").
Numbers like 1,500,000.00 count as ONE word.

  kind_patterns() → {"asksForLogin": KindPattern(regex, line_words), …}   (built once)
     Each line is a named group (l0, l1 …), so a match knows which line found it:
     line_words["l3"] = the words of that line - a "not" that is PART of the phrase
     ("could not be delivered") isn't taken as "never" by negation.py

Called by:  check_phrases.py
Uses:       ../risk_common/look_alike_letters.py (the look-alike table)
"""

import re
import unicodedata
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from content_risk.normalize_text import simple_form
from risk_common.look_alike_letters import HACKER_DIGITS, look_alike_table

DATA = Path(__file__).parent / "data"
PHRASE_FILES = ["phrases_en.txt", "phrases_he.txt"]
HEBREW_PREFIX = "[והבכלמש]{0,3}"
SEPARATOR = r"(?:[^\w.!?]|(?<=\d)\.(?=\d)){1,20}"          # spaces and signs between two words
GAP_WORD = r"(?:\d[\d,.]{0,30}\d|\w{1,40})"                 # one word (or one number) in between
GAP = f"{SEPARATOR}(?:{GAP_WORD}{SEPARATOR}){{0,3}}"
EXTRA_LOOK_ALIKES = {"a": "@", "s": "$", "i": "1|", "l": "1|", "o": "0", "g": "9", "b": "8"}
LETTER_PAIRS = {"m": "rn", "w": "vv"}                       # two letters that look like one
ALLOWED_ALPHABETS = {"LATIN", "CYRILLIC", "GREEK", "ARMENIAN", "CHEROKEE", "DIGIT", "COPTIC"}


@dataclass(frozen=True)
class KindPattern:
    regex: re.Pattern
    line_words: dict      # {"l0": frozenset of that line's words, …}

    def words_of(self, match) -> frozenset:
        return self.line_words.get(match.lastgroup, frozenset())


@cache
def kind_patterns() -> dict[str, KindPattern]:
    lines_by_kind = {}
    for file_name in PHRASE_FILES:
        kind = None
        for line in (DATA / file_name).read_text("utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if line.startswith("[") and line.endswith("]"):
                kind = line[1:-1].strip()
            elif line and kind:
                lines_by_kind.setdefault(kind, []).append(line.lower())
    patterns = {}
    for kind, lines in lines_by_kind.items():
        regex = re.compile("|".join(f"(?P<l{number}>{line_pattern(line)})" for number, line in enumerate(lines)))
        line_words = {f"l{number}": frozenset(word.strip("*=") for word in re.split(r"[\s|~]+", line) if word)
                      for number, line in enumerate(lines)}
        patterns[kind] = KindPattern(regex, line_words)
    return patterns


def line_pattern(line: str) -> str:
    groups = [group.strip() for group in line.split("~") if group.strip()]
    return r"(?<!\w)" + GAP.join(group_pattern(group) for group in groups) + r"(?!\w)"


def group_pattern(group: str) -> str:
    choices = sorted({choice.strip() for choice in group.split("|") if choice.strip()}, key=len, reverse=True)
    return "(?:" + "|".join(SEPARATOR.join(word_pattern(word) for word in choice.split()) for choice in choices) + ")"


def word_pattern(word: str) -> str:
    if any(0x0590 <= ord(ch) <= 0x05FF for ch in word):      # a Hebrew word
        prefix = "" if word.startswith("=") else HEBREW_PREFIX
        return prefix + "".join(r"\w*" if ch == "*" else re.escape(ch) for ch in word.lstrip("="))
    return "".join(letter_pattern(ch) for ch in word)


def letter_pattern(ch: str) -> str:
    if ch == "*":
        return r"\w*"
    look_alikes = letter_look_alikes().get(ch)
    if not look_alikes:
        return re.escape(ch)
    one = "[" + "".join(re.escape(c) for c in sorted(look_alikes | {ch})) + "]"
    return f"(?:{one}|{LETTER_PAIRS[ch]})" if ch in LETTER_PAIRS else one


@cache
def letter_look_alikes() -> dict[str, frozenset]:
    """For each English letter: the characters that look like it (after normalize_text's simple form)."""
    found = {letter: set(EXTRA_LOOK_ALIKES.get(letter, "")) for letter in "abcdefghijklmnopqrstuvwxyz"}
    for digit, letter in HACKER_DIGITS.items():
        found[letter].add(digit)
    for source, target in look_alike_table().items():
        letter = target.casefold()
        form = simple_form(source)
        if letter in found and len(form) == 1 and form != letter and alphabet_of(form) in ALLOWED_ALPHABETS:
            found[letter].add(form)
    return {letter: frozenset(chars) for letter, chars in found.items()}


def alphabet_of(ch: str) -> str:
    return unicodedata.name(ch, "UNKNOWN").split(" ")[0]
