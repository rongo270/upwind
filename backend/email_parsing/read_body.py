"""Finds the email's message text (the "content").

Rules:
- When there are two versions of the same message (text + HTML), the plain text wins.
  The HTML is used only when there is no (non-empty) text version — then it is turned into text.
- Text pieces around files (e.g. "Part one" [photo] "Part two") are all kept, in order.
- Files and attached emails are skipped — read_attachments.py lists those.

Returns {"text": ..., "source": "text" | "html" | "none", "isCut": bool, "shownChars": int}
"""

from email_parsing.decode_text import decode_bytes
from email_parsing.html_to_text import html_to_text
from email_parsing.is_file_part import is_file_part
from email_parsing.limits import MAX_BODY_CHARS, MAX_DEPTH, MAX_HTML_CHARS, MAX_PARTS


def read_body(message, warnings) -> dict:
    found = FoundText()
    collect_text(message, 0, found, warnings)

    text = "\n\n".join(piece.strip("\n") for piece in found.pieces if piece.strip())
    if not text.strip():
        source = "none"
    elif found.used_html and not found.used_plain:
        source = "html"
    else:
        source = "text"
    return make_content(text, source, was_cut=found.was_cut)


def make_content(text: str, source: str, was_cut: bool = False) -> dict:
    is_cut = was_cut or len(text) > MAX_BODY_CHARS
    return {
        "text": text[:MAX_BODY_CHARS],
        "source": source,
        "isCut": is_cut,
        "shownChars": MAX_BODY_CHARS,
    }


class FoundText:
    def __init__(self):
        self.pieces = []
        self.used_plain = False
        self.used_html = False
        self.was_cut = False
        self.parts_visited = 0


def collect_text(part, depth, found, warnings):
    found.parts_visited += 1
    if found.parts_visited > MAX_PARTS:
        warnings.add("tooManyParts")
        return
    if depth > MAX_DEPTH:
        warnings.add("tooDeep")
        return
    if is_file_part(part):
        return

    content_type = part.get_content_type()

    if part.is_multipart():
        children = [child for child in part.get_payload() if not is_file_part(child)]
        if content_type == "multipart/alternative":
            collect_best_version(children, depth, found, warnings)
        else:
            for child in children:
                collect_text(child, depth + 1, found, warnings)
    elif content_type == "text/html":
        html = part_text(part, warnings)
        if len(html) > MAX_HTML_CHARS:
            html = html[:MAX_HTML_CHARS]
            found.was_cut = True
        found.pieces.append(html_to_text(html))
        found.used_html = True
    else:
        # text/plain — or a broken multipart whose parts couldn't be found: show it as text
        found.pieces.append(part_text(part, warnings))
        found.used_plain = True


def collect_best_version(children, depth, found, warnings):
    """multipart/alternative = the same message in several versions. Take just one."""
    plain = [c for c in children if c.get_content_type() == "text/plain"]
    if plain and part_text(plain[0], warnings).strip():
        collect_text(plain[0], depth + 1, found, warnings)
        return
    html = [c for c in children if c.get_content_type() == "text/html"]
    if html:
        collect_text(html[0], depth + 1, found, warnings)
        return
    containers = [c for c in children if c.is_multipart()]
    if containers:  # e.g. multipart/related = HTML + its pictures
        collect_text(containers[0], depth + 1, found, warnings)


def part_text(part, warnings) -> str:
    """The decoded text of one part (base64 / quoted-printable undone, charset applied)."""
    payload = part.get_payload(decode=True)
    if payload is None:
        payload = b""
    return decode_bytes(payload, part.get_content_charset(), warnings)
