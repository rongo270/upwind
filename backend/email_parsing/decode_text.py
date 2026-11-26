"""Turns bytes into readable text, even when the email lies about its character set.

Order: the charset the email declares → UTF-8 → Windows-1252 (never fails).
Also cleans the text so it is always safe to send to the page.

Called by:  almost every reader of the email - read_body.py, read_headers (via decode_header_value.py),
            read_attachments.py, ../link_finding/…, ../reader_view/…
            part_text() is the one to use for "the text inside this part of the email".
"""

import re

# Charset names that emails use but Python knows under another name.
CHARSET_ALIASES = {
    "iso-8859-8-i": "iso-8859-8",   # Hebrew (logical order)
    "iso-8859-8-e": "iso-8859-8",   # Hebrew (explicit order)
    "gb2312": "gb18030",            # Chinese - gb18030 covers what senders really use
    "gbk": "gb18030",
    "x-gbk": "gb18030",
    "ks_c_5601-1987": "cp949",      # Korean
    "x-sjis": "shift_jis",          # Japanese
    "utf8": "utf-8",
    "unicode-1-1-utf-7": "utf-7",
}

CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
LONE_SURROGATES = re.compile(r"[\ud800-\udfff]")
# Invisible characters that flip the order of text, e.g. "invoice‮fdp.exe" looks like
# "invoiceexe.pdf". We show them as visible markers instead of letting them trick the reader.
DIRECTION_TRICKS = re.compile(r"[‪-‮⁦-⁩]")


def part_text(part, warnings) -> str:
    """The decoded text of one part of the email (base64 / quoted-printable undone, charset applied)."""
    payload = part.get_payload(decode=True)
    if payload is None:
        payload = b""
    return decode_bytes(payload, part.get_content_charset(), warnings)


def decode_bytes(data: bytes, charset: str | None, warnings=None) -> str:
    if charset:
        name = charset.strip().strip('"').lower()
        name = CHARSET_ALIASES.get(name, name)
        try:
            return clean_text(data.decode(name))
        except Exception:  # unknown charset, or the bytes don't match it
            if warnings is not None:
                warnings.add("badCharset", charset[:40])

    try:
        return clean_text(data.decode("utf-8"))
    except UnicodeDecodeError:
        return clean_text(data.decode("cp1252", errors="replace"))


def clean_text(text: str) -> str:
    """Removes characters that can break the page or the JSON reply."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = LONE_SURROGATES.sub("�", text)
    return CONTROL_CHARS.sub("", text)


def show_direction_tricks(text: str) -> str:
    return DIRECTION_TRICKS.sub(lambda match: f"[U+{ord(match.group()):04X}]", text)
