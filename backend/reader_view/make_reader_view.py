"""THE MAIN FILE for the reader view: the email shown like a mail app shows it - but safely.

  make_reader_view(message, links, warnings) → {"kind": "html" | "text" | "none", "html": safe HTML}

1. picks the parts a mail app would show - the HTML version first (../email_parsing/message_parts.py)
2. makes a SAFE copy of each part:  HTML → safe_html.py,  plain text → text_to_html.py
3. marks every link with its number in our Links list, so the page can show it on hover

Called by:  ../email_parsing/split_email.py
Uses:       ../email_parsing/message_parts.py, ../email_parsing/decode_text.py (part_text),
            safe_html.py, text_to_html.py, inline_images.py,
            ../link_finding/real_address.py + link_list.py (cut) - to match a link to its number
"""

from email_parsing.decode_text import part_text
from email_parsing.message_parts import find_message_parts
from link_finding.link_list import cut
from link_finding.real_address import read_real_address
from reader_view.inline_images import find_inline_images
from reader_view.safe_html import make_safe_html
from reader_view.text_to_html import text_to_safe_html


def make_reader_view(message, links: list[dict], warnings) -> dict:
    link_number = make_link_numberer(links)
    inline_images = find_inline_images(message, warnings)  # → inline_images.py

    pieces, has_html = [], False
    for part in find_message_parts(message, "html", warnings):  # → message_parts.py
        text = part_text(part, warnings)
        if part.get_content_type() == "text/html":
            pieces.append(make_safe_html(text, link_number, inline_images))  # → safe_html.py
            has_html = True
        elif text.strip():
            pieces.append(text_to_safe_html(text, link_number))  # → text_to_html.py

    return finish("".join(pieces), has_html)


def make_text_reader_view(text: str, links: list[dict]) -> dict:
    """For pasted text without headers."""
    return finish(text_to_safe_html(text, make_link_numberer(links)), has_html=False)


def finish(html: str, has_html: bool) -> dict:
    if not html.strip():
        return {"kind": "none", "html": ""}
    return {"kind": "html" if has_html else "text", "html": html}


def make_link_numberer(links: list[dict]):
    """Returns a function: written link → its number in the Links list (or None)."""
    numbers = {}
    for number, link in enumerate(links):
        numbers.setdefault(link["realUrl"], number)

    def link_number(written: str):
        real = read_real_address(written)  # read like a browser - the same way the Links list was made
        return numbers.get(cut(real.url)) if real else None

    return link_number
