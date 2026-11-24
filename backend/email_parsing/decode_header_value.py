"""Turns one raw header value into readable text.

Handles:
- encoded words like  =?UTF-8?B?16nXnNeV150=?=  (common for Hebrew subjects and names)
- raw 8-bit bytes in headers (some mail programs send UTF-8 without encoding it)
- long headers folded over several lines
- broken encodings — then the value is shown as it is, never an error
"""

import re
from email.header import decode_header

from email_parsing.decode_text import clean_text, decode_bytes, show_direction_tricks
from email_parsing.limits import MAX_HEADER_VALUE_CHARS

FOLDED_LINE = re.compile(r"\r?\n[ \t]*")
RAW_8BIT = re.compile(r"[\udc80-\udcff]")


def decode_header_value(raw_value, warnings=None) -> str:
    text = restore_raw_8bit(str(raw_value))
    text = FOLDED_LINE.sub(" ", text)
    if len(text) > MAX_HEADER_VALUE_CHARS:
        text = text[:MAX_HEADER_VALUE_CHARS] + "…"

    try:
        chunks = decode_header(text)
    except Exception:  # e.g. broken base64 inside =?...?B?...?=
        return finish(text)

    pieces = []
    for chunk, charset in chunks:
        if isinstance(chunk, str):
            pieces.append(chunk)
        elif charset is None:
            # Plain (not encoded) text — decode_header stored it this way.
            pieces.append(chunk.decode("raw-unicode-escape", errors="replace"))
        else:
            pieces.append(decode_bytes(chunk, charset, warnings))
    return finish("".join(pieces))


def restore_raw_8bit(text: str) -> str:
    """Python keeps raw 8-bit header bytes as special placeholder characters — turn them back into text."""
    if not RAW_8BIT.search(text):
        return text
    return decode_bytes(text.encode("utf-8", "surrogateescape"), None)


def finish(text: str) -> str:
    return show_direction_tricks(clean_text(text)).strip()
