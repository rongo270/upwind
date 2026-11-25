"""Is this picture a TRACKING PIXEL? — an invisible picture that tells the sender you opened the email.

When a mail app loads the picture, the sender's server learns the email was opened (and when).
It is made invisible, so the reader never notices it. We recognise it by its size or by hiding:
  <img src="…" width="1" height="1">                 tiny (3 × 3 pixels or less)
  <img src="…" width="0">                            zero size
  <img src="…" style="width:1px; height:1px">        tiny, set in CSS
  <img src="…" style="display:none">                 hidden (also visibility:hidden, opacity:0)

is_tracking_pixel({"width": "1", "height": "1"}) → True

Called by:  find_links_in_html.py           — gives the picture's link the note "trackingPixel"
            ../reader_view/safe_html.py      — shows a visible "tracking pixel" badge in its place
Uses:       nothing of ours
"""

import re

TINY = 3  # pixels

NUMBER = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*(?:px)?\s*$", re.IGNORECASE)
CSS_SIZE = re.compile(r"(?<![-\w])(width|height)\s*:\s*(\d+(?:\.\d+)?)\s*px", re.IGNORECASE)
CSS_HIDDEN = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0(?:\.0*)?\s*(?:;|!|$)", re.IGNORECASE)


def is_tracking_pixel(attributes: dict) -> bool:
    width = read_number(attributes.get("width"))
    height = read_number(attributes.get("height"))
    style = attributes.get("style") or ""
    for name, value in CSS_SIZE.findall(style):
        if name.lower() == "width":
            width = float(value)
        else:
            height = float(value)

    if width == 0 or height == 0:
        return True
    if width is not None and height is not None and width <= TINY and height <= TINY:
        return True
    return CSS_HIDDEN.search(style) is not None


def read_number(value) -> float | None:
    match = NUMBER.match(value or "")
    return float(match.group(1)) if match else None
