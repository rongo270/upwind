"""What an HTML or SVG attachment does - a common trick now: a fake LOGIN PAGE sent as a file
(it opens from your own computer, so web filters never see it). Read as text only; never shown or run.

  inspect_page(data, is_picture) → PageFacts
     password_field   an <input type="password"> - a login form inside a file is a fake login page
     picture_script   an SVG picture with code in it (<script>, onload=, javascript:) - pictures never need code
     picture_link     an SVG picture that is a LINK (<a href=…>) - a "Play voicemail" button sent as a file
     builds_file      "HTML smuggling": code that builds a file and downloads it (atob + Blob / createObjectURL)
     code_words       code that hides or moves the page: atob, eval, document.write, window.location …
(Its links were already found by ../link_finding/find_links.py.)

Called by:  inspect_file.py
Uses:       ../email_parsing/limits.py
"""

import re
from dataclasses import dataclass, field

from email_parsing.limits import MAX_PAGE_FILE_CHARS

PASSWORD_FIELD = re.compile(r"<input\b[^>]{0,1000}\btype\s*=\s*[\"']?password", re.IGNORECASE)
PICTURE_LINK = re.compile(r"<a\b[^>]{0,1000}\bhref\s*=", re.IGNORECASE)
SCRIPT = re.compile(r"<script\b|\son[a-z]{3,20}\s*=|javascript:", re.IGNORECASE)
BUILDS_FILE = re.compile(r"new\s+blob\b|createobjecturl|mssaveoropenblob", re.IGNORECASE)
LONG_BASE64 = re.compile(r"[A-Za-z0-9+/]{20000,}={0,2}")
CODE_WORDS = ["atob(", "eval(", "document.write", "window.location", "location.href", "location.replace",
              "unescape(", "fromcharcode", "http-equiv=\"refresh\"", "http-equiv='refresh'"]


@dataclass
class PageFacts:
    password_field: bool = False
    picture_link: bool = False
    picture_script: bool = False
    builds_file: bool = False
    code_words: list = field(default_factory=list)


def inspect_page(data: bytes, is_picture: bool) -> PageFacts:
    text = data[:MAX_PAGE_FILE_CHARS].decode("utf-8", "replace")
    lower = text.lower()
    has_script = SCRIPT.search(text) is not None
    return PageFacts(
        password_field=PASSWORD_FIELD.search(text) is not None,
        picture_script=is_picture and has_script,
        picture_link=is_picture and PICTURE_LINK.search(text) is not None,
        builds_file=bool(BUILDS_FILE.search(text)) and ("atob(" in lower or LONG_BASE64.search(text) is not None),
        code_words=[word for word in CODE_WORDS if word in lower] if "<script" in lower else [],
    )
