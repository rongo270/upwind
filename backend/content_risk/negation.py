"""Is a found phrase CANCELLED by a "never" / "not"?  Banks write "We will never ask for your password".

A phrase is cancelled when a negation word stands
  - up to 5 words BEFORE it, in the same part of the sentence (until . ! ? : ; , or a line break), or
  - INSIDE it, between its own words ("your account has not been suspended")
    - words that are part of the phrase itself don't count ("could not be delivered").
BUT a condition turns it back into a threat: "IF you do not verify your account, it will be closed".

  English negations:  never, not, no, don't, won't, cannot, can't, didn't, doesn't, nobody
  Hebrew negations:   לא, אין, מעולם   (also with a prefix: ולא, שלא). "לעולם לא" / "אף פעם לא" contain לא.
                      Not "אל" (it also means "to") and not "אף" / "לעולם" alone ("even" / "forever").
  Conditions:         if, unless, otherwise · אם, במידה, אחרת

is_negated(text, start, end, phrase_words) → True / False   (text = normalize_text.py's simple form)

Called by:  check_phrases.py
Uses:       nothing of ours
"""

import re

NEGATIONS = {"never", "not", "no", "don't", "dont", "won't", "wont", "cannot", "can't", "didn't", "doesn't", "nobody",
             "לא", "אין", "מעולם"}
CONDITIONS = {"if", "unless", "otherwise", "אם", "במידה", "אחרת"}
HEBREW_PREFIXES = "והבכלמש"
CLAUSE_END = ".!?:;,\n"
WORD = re.compile(r"[\w']+")
LOOK_BACK_CHARS = 300
WORDS_BEFORE = 5


def is_negated(text: str, start: int, end: int, phrase_words: frozenset) -> bool:
    window = text[max(0, start - LOOK_BACK_CHARS):start]
    clause = window[max(window.rfind(mark) for mark in CLAUSE_END) + 1:]
    before = WORD.findall(clause)
    inside = [word for word in WORD.findall(text[start:end]) if word not in phrase_words]
    if not any(is_one_of(word, NEGATIONS) for word in before[-WORDS_BEFORE:] + inside):
        return False
    return not any(is_one_of(word, CONDITIONS) for word in before)


def is_one_of(word: str, words: set) -> bool:
    """"ולא" is "and not": a Hebrew word may carry one prefix letter."""
    return word in words or (len(word) > 1 and word[0] in HEBREW_PREFIXES and word[1:] in words)
