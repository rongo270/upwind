"""Check: a link that points to a dangerous FILE — only for links you can click.

Takes the REAL address apart with Python's built-in urllib (safe here: it is the address already
read the browser's way):
  - the last part of the path:            https://evil.com/files/invoice.pdf.exe
  - ?parameter values that are file names: https://evil.com/download?file=invoice.pdf.exe
Dots hidden as %2E — even twice, %252E — are decoded first (up to 3 times).
The rule for the name itself is ../risk_common/file_name_risk.py (shared with attachments).

Called by:  score_links.py
Uses:       ../risk_common/file_name_risk.py
"""

from urllib.parse import parse_qsl, unquote, urlsplit

from risk_common.file_name_risk import file_name_findings

FILE_SCHEMES = {"http", "https", "ftp", "file"}


def check_file_link(link: dict, context) -> list[dict]:
    if not context.is_clickable(link) or link["scheme"] not in FILE_SCHEMES:
        return []
    parts = urlsplit(link["realUrl"])
    names = [last_part(parts.path)] + [last_part(value) for _name, value in parse_qsl(parts.query)]

    found = []
    for name in names:
        if name and "." in name:
            found += file_name_findings(name)   # → ../risk_common/file_name_risk.py
    return found


def last_part(path: str) -> str:
    return decode_fully(path).rstrip("/").rsplit("/", 1)[-1]


def decode_fully(text: str) -> str:
    for _ in range(3):
        decoded = unquote(text)
        if decoded == text:
            break
        text = decoded
    return text
