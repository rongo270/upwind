"""Which TEXT the wording check reads — and how a found phrase is shown and marked.

  content_pieces(message, subject, content) → [Piece, …]
     subject   the email's subject
     body      the Content tab's text (content["text"]) — what is found here is MARKED in the tab
     html      the HTML version as text, when the Content tab shows the plain-text version: an attacker can
               keep the plain text innocent and put the phishing in the HTML — which mail apps show
  Only the email itself: attached emails are listed in the Files tab (the attachments step checks them).
  Each piece is cut to MAX_WORDING_CHARS and cleaned by normalize_text.py.

  piece.highlight(start, end, strength, code) → {"start", "end", "strength", "code"} — a place to mark,
                                                 counted the way the page counts (UTF-16)
  example_text(text) → a found phrase, ready to show: invisible characters out, spaces joined, cut

Called by:  score_content.py, check_phrases.py, check_text_tricks.py
Uses:       normalize_text.py, ../email_parsing/ (message_parts.py, html_to_text.py, decode_text.py, limits.py)
"""

import re
from dataclasses import dataclass

from content_risk.normalize_text import CleanText, normalize
from email_parsing.decode_text import part_text
from email_parsing.html_to_text import html_to_text
from email_parsing.limits import MAX_EXAMPLE_CHARS, MAX_HTML_CHARS, MAX_WORDING_CHARS
from email_parsing.message_parts import find_message_parts
from email_parsing.parse_warnings import ParseWarnings
from risk_common.hidden_characters import INVISIBLE

SPACES = re.compile(r"\s+")


@dataclass
class Piece:
    where: str          # "subject" | "body" | "html"
    clean: CleanText
    shown: bool         # is it the Content tab's text (so its finds can be marked)?

    def highlight(self, start: int, end: int, strength: str, code: str) -> dict:
        return {"start": self.clean.utf16(start), "end": self.clean.utf16(end), "strength": strength, "code": code}


def content_pieces(message, subject: str, content: dict) -> list[Piece]:
    pieces = []
    if subject:
        pieces.append(Piece("subject", normalize(subject[:MAX_WORDING_CHARS]), shown=False))
    if content.get("text"):
        pieces.append(Piece("body", normalize(content["text"][:MAX_WORDING_CHARS]), shown=True))
    if message is not None and content.get("source") == "text":
        html = html_version(message)
        if html:
            pieces.append(Piece("html", normalize(html[:MAX_WORDING_CHARS]), shown=False))
    return pieces


def html_version(message) -> str:
    """The text of the email's HTML version (reading problems were already reported by read_body.py)."""
    quiet = ParseWarnings()
    texts = []
    for part in find_message_parts(message, "html", quiet):  # → ../email_parsing/message_parts.py
        if part.get_content_type() == "text/html":
            texts.append(html_to_text(part_text(part, quiet)[:MAX_HTML_CHARS]))
    return "\n\n".join(texts)


def example_text(text: str) -> str:
    text = SPACES.sub(" ", "".join(ch for ch in text if ch not in INVISIBLE)).strip()
    return text if len(text) <= MAX_EXAMPLE_CHARS else text[:MAX_EXAMPLE_CHARS] + "…"
