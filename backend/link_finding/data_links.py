"""Reads a data: link — a link that carries a whole file inside itself.

  data:text/html;base64,PGZvcm0gYWN0aW9uPSJodHRwczovL2V2aWwuY29tIj4…
is a complete fake login page that needs no website at all. If a data: link holds HTML or
text, the links inside it are returned (they are hidden inside this link).

Called by:  link_list.py — LinkList.hidden_links, for every data: link
Uses:       find_links_in_html.py, find_links_in_text.py — to search what's inside
            email_parsing/decode_text.py                 — bytes → text
"""

import base64
from urllib.parse import unquote, unquote_to_bytes

from email_parsing.decode_text import decode_bytes
from email_parsing.limits import MAX_DATA_LINK_BYTES


def links_inside_data_link(url: str, budget, html_depth: int) -> list[str]:
    from link_finding.find_links_in_html import find_links_in_html   # here, to avoid a loop of imports
    from link_finding.find_links_in_text import find_links_in_text

    header, comma, data = url[len("data:"):].partition(",")
    if not comma:
        return []
    media_type = header.split(";")[0].strip().lower() or "text/plain"
    is_base64 = header.lower().rstrip().endswith(";base64")

    try:
        if is_base64:
            raw = base64.b64decode(unquote(data)[: MAX_DATA_LINK_BYTES * 2] + "==", validate=False)
        else:
            raw = unquote_to_bytes(data[: MAX_DATA_LINK_BYTES * 3])
    except Exception:
        return []
    text = decode_bytes(raw[:MAX_DATA_LINK_BYTES], None)

    if "html" in media_type or "svg" in media_type or "xml" in media_type:
        return [link for link, _where, _text, _notes in find_links_in_html(text, budget, html_depth + 1)]
    if media_type.startswith("text/"):
        return [link for link, _notes in find_links_in_text(text, budget)]
    return []
