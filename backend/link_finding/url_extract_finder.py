"""Runs URLExtract (an outside library) safely, as a second opinion for links without http://.

We tested it: it is good at "paypal-secure.com/login", but slow on junk text (~3.5 s per MB)
and it throws an error after 10,000 links. So:
- it gets at most MAX_URLEXTRACT_CHARS of text per email (the "budget")
- "words" longer than 2,000 characters are skipped (our own finders still search them)
- its "too many links" error is caught and the links found so far are kept
- one search at a time (it is not made for several threads at once)
It never uses the internet: it has its own copy of the list of web-address endings.

Called by:  find_links_in_text.py - find_with_urlextract (finder 6)
            link_list.py          - creates one UrlExtractBudget per email
Uses:       the urlextract package (outside library, in requirements.txt)
"""

import logging
import re
import threading

from urlextract import URLExtract
from urlextract.urlextract_core import URLExtractError

from email_parsing.limits import MAX_URLEXTRACT_CHARS

logging.getLogger("urlextract").setLevel(logging.WARNING)

VERY_LONG_WORD = re.compile(r"\S{2001,}")

_extractor = None
_lock = threading.Lock()


class UrlExtractBudget:
    """How much more text URLExtract may read for the current email."""

    def __init__(self, chars: int = MAX_URLEXTRACT_CHARS):
        self.chars_left = chars

    def take(self, text: str) -> str:
        allowed = text[: self.chars_left]
        self.chars_left -= len(allowed)
        return allowed


def find_with_urlextract(text: str, budget: UrlExtractBudget | None) -> list[tuple[str, int, int]]:
    """Returns [(link, start, end)] - start/end are positions in `text`."""
    if budget is None:
        return []
    text = budget.take(text)
    if not text:
        return []
    # Replace very long words by spaces of the same length, so positions stay correct.
    text = VERY_LONG_WORD.sub(lambda match: " " * len(match.group()), text)

    with _lock:
        try:
            found = get_extractor().find_urls(text, get_indices=True)
        except URLExtractError as error:
            found = error.data or []
        except Exception:
            return []

    results = []
    for item in found:
        if isinstance(item, tuple) and len(item) == 2 and isinstance(item[1], tuple):
            link, (start, end) = item
            results.append((link, start, end))
    return results


def get_extractor() -> URLExtract:
    global _extractor
    if _extractor is None:
        _extractor = URLExtract(extract_localhost=False, extract_email=False)
    return _extractor
