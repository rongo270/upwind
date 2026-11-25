"""Plain-text emails for the reader view: the text, safely escaped, line breaks kept, and every
link marked (data-link="N") so hovering it shows where it really goes.

text_to_safe_html(text, link_number) → safe HTML text

Called by:  make_reader_view.py
Uses:       ../link_finding/find_links_in_text.py (find_link_positions — where each link is)
"""

import html as html_escaping

from link_finding.find_links_in_text import find_link_positions


def text_to_safe_html(text: str, link_number) -> str:
    pieces, position = [], 0
    for start, end, written in find_link_positions(text):
        pieces.append(escape(text[position:start]))
        number = link_number(written)
        mark = f' data-link="{number}"' if number is not None else ""
        pieces.append(f'<a data-has-link="1" tabindex="0"{mark}>{escape(text[start:end])}</a>')
        position = end
    pieces.append(escape(text[position:]))
    return f'<div class="md-plain-text">{"".join(pieces)}</div>'


def escape(text: str) -> str:
    return html_escaping.escape(text, quote=True)
