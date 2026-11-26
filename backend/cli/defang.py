""""Defangs" links in text that leaves the app - they can't turn into a clickable link where pasted.
The same rules as the page's ../../frontend/tab-actions/defang.js:
    https://evil.com/login  → hxxps://evil[.]com/login        www.evil.com → www[.]evil.com

  defang_text(text) → every full link (and "www.") inside the text, defanged

Called by:  summary_text.py, ../check_email.py (--json)
Uses:       nothing of ours
"""

import re

LINKS_IN_TEXT = re.compile(r"\b(?:https?|ftp)://[^\s<>\"']+", re.IGNORECASE)
URL_PARTS = re.compile(r"^([a-z][a-z0-9+.\-]*):(//)?([^/?#]*)(.*)$", re.IGNORECASE | re.DOTALL)
WWW = re.compile(r"\bwww\.", re.IGNORECASE)


def defang_url(url: str) -> str:
    parts = URL_PARTS.match(url)
    if not parts:
        return url.replace(".", "[.]")
    scheme, slashes, host, rest = parts.group(1), parts.group(2) or "", parts.group(3), parts.group(4)
    if scheme.lower() == "mailto":
        return "mailto:" + re.sub(r"@([^?]*)", lambda m: "@" + m.group(1).replace(".", "[.]"), host + rest, count=1)
    safe_scheme = re.sub(r"^http", "hxxp", scheme, flags=re.IGNORECASE)
    safe_scheme = re.sub(r"^ftp$", "fxp", safe_scheme, flags=re.IGNORECASE)
    return f"{safe_scheme}:{slashes}{host.replace('.', '[.]')}{rest}"


def defang_text(text: str) -> str:
    return WWW.sub(lambda m: m.group()[:-1] + "[.]", LINKS_IN_TEXT.sub(lambda m: defang_url(m.group()), text))
