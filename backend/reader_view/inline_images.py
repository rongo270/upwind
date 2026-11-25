"""Pictures that travel INSIDE the email (a logo with a Content-ID, used as <img src="cid:logo">).

They need no internet, so the reader view can show them safely: each one is turned into a
data: address (the picture itself, written as text). Only normal picture types are used
(not SVG, which can contain code), and only up to the size limits in limits.py.

find_inline_images(message, warnings) → {"logo123": "data:image/png;base64,…"}

Called by:  make_reader_view.py
Uses:       ../email_parsing/walk_parts.py
"""

import base64

from email_parsing.limits import MAX_INLINE_IMAGE_BYTES, MAX_INLINE_IMAGES_BYTES
from email_parsing.walk_parts import walk_parts

SHOWABLE_TYPES = {"image/png", "image/jpeg", "image/gif", "image/webp", "image/bmp"}


def find_inline_images(message, warnings) -> dict[str, str]:
    images, total = {}, 0
    for part, _depth in walk_parts(message, warnings):
        content_id = part.get("Content-ID")
        content_type = part.get_content_type()
        if not content_id or content_type not in SHOWABLE_TYPES:
            continue
        data = part.get_payload(decode=True) or b""
        if not data or len(data) > MAX_INLINE_IMAGE_BYTES or total + len(data) > MAX_INLINE_IMAGES_BYTES:
            continue
        total += len(data)
        images[content_id_key(str(content_id))] = f"data:{content_type};base64,{base64.b64encode(data).decode()}"
    return images


def content_id_key(content_id: str) -> str:
    """"<logo123>" and "cid:logo123" both become "logo123"."""
    key = content_id.strip()
    if key.lower().startswith("cid:"):
        key = key[4:]
    return key.strip().strip("<>").strip().lower()
