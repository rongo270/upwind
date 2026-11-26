"""Finds the email's message text (the "content" - the Content tab).

Rules:
- When there are two versions of the same message (text + HTML), the plain text wins.
  The HTML is used only when there is no (non-empty) text version - then it is turned into text.
- Text pieces around files (e.g. "Part one" [photo] "Part two") are all kept, in order.
- Files and attached emails are skipped - read_attachments.py lists those.

Returns {"text": ..., "source": "text" | "html" | "none", "isCut": bool, "shownChars": int}

Called by:  split_email.py
Uses:       message_parts.py (which parts are the message), html_to_text.py, decode_text.py
"""

from email_parsing.decode_text import part_text
from email_parsing.html_to_text import html_to_text
from email_parsing.limits import MAX_BODY_CHARS, MAX_HTML_CHARS
from email_parsing.message_parts import find_message_parts


def read_body(message, warnings) -> dict:
    pieces, used_plain, used_html, was_cut = [], False, False, False

    for part in find_message_parts(message, "text", warnings):  # → message_parts.py
        text = part_text(part, warnings)
        if part.get_content_type() == "text/html":
            if len(text) > MAX_HTML_CHARS:
                text, was_cut = text[:MAX_HTML_CHARS], True
            pieces.append(html_to_text(text))  # → html_to_text.py
            used_html = True
        else:
            pieces.append(text)
            used_plain = True

    text = "\n\n".join(piece.strip("\n") for piece in pieces if piece.strip())
    if not text.strip():
        source = "none"
    elif used_html and not used_plain:
        source = "html"
    else:
        source = "text"
    return make_content(text, source, was_cut=was_cut)


def make_content(text: str, source: str, was_cut: bool = False) -> dict:
    is_cut = was_cut or len(text) > MAX_BODY_CHARS
    return {
        "text": text[:MAX_BODY_CHARS],
        "source": source,
        "isCut": is_cut,
        "shownChars": MAX_BODY_CHARS,
    }
