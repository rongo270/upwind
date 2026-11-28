"""The main file of the wording check: does the TEXT of the email sound like phishing?

    score_content(message, all_headers, content) → {"level", "reasons", "highlights"}
       highlights = where to mark the found words in the Content tab's text
                    [{"start", "end", "strength", "code"}] - counted the way the page counts (UTF-16)

  content_text.py      which text: the subject, the Content tab's text, the HTML version
  normalize_text.py    one simple form first, so tricks can't hide words
  check_phrases.py     the phrases phishing uses - English and Hebrew lists in data/
  check_text_tricks.py words that mix alphabets, invisible characters inside words
  check_callback.py    "call us to cancel" - a phone number + cancel + money (callback scams have no link)
The level uses the SAME rules as links and the sender (../risk_common/risk_levels.py):
any strong finding → high · 2 different medium → high · 1 medium → medium · otherwise low.
A check that crashes is logged and skipped - the scan always finishes.
Pasted text (no headers) is checked too: message=None, all_headers=[].

Called by:  ../email_parsing/split_email.py
Uses:       the check_*.py files, content_text.py, ../risk_common/brand_match.py (all_brands),
            ../risk_common/risk_levels.py, ../email_parsing/limits.py
"""

import logging
from dataclasses import dataclass

from content_risk.check_callback import check_callback
from content_risk.check_phrases import check_phrases
from content_risk.check_text_tricks import check_text_tricks
from content_risk.content_text import content_pieces
from email_parsing.limits import MAX_HIGHLIGHTS
from risk_common.brand_match import all_brands
from risk_common.risk_levels import STRENGTHS, decide_level, finding, sort_findings

CHECKS = [check_phrases, check_text_tricks, check_callback]
log = logging.getLogger(__name__)


@dataclass
class WordingContext:
    brands: list


def score_content(message, all_headers: list[dict], content: dict) -> dict:
    subject = next((h["value"] for h in all_headers if h["name"].lower() == "subject"), "")
    pieces = content_pieces(message, subject, content)          # → content_text.py
    context = WordingContext(brands=all_brands(all_headers))     # → ../risk_common/brand_match.py
    findings, highlights = [], []
    for check in CHECKS:
        try:
            found, marks = check(pieces, context)
            findings += found
            highlights += marks
        except Exception:
            log.exception("wording check %s failed", check.__name__)
            findings.append(finding("checkCouldNotRun", "weak", check=check.__name__))   # → the grade lists it
    findings = sort_findings(findings)
    return {"level": decide_level(findings), "reasons": findings, "highlights": keep_apart(highlights)}


def keep_apart(highlights: list[dict]) -> list[dict]:
    """Marks never overlap: where two overlap, the stronger one stays. In text order."""
    kept = []
    for mark in sorted(highlights, key=lambda m: (STRENGTHS.index(m["strength"]), m["start"]))[:MAX_HIGHLIGHTS * 3]:
        if all(mark["end"] <= other["start"] or mark["start"] >= other["end"] for other in kept):
            kept.append(mark)
        if len(kept) >= MAX_HIGHLIGHTS:
            break
    return sorted(kept, key=lambda m: m["start"])
