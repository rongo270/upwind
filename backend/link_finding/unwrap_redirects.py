"""Finds the real link hidden inside a "wrapper" link (redirects and safe-link services).

  https://nam02.safelinks.protection.outlook.com/?url=https%3A%2F%2Fevil.com  → https://evil.com
  https://urldefense.proofpoint.com/v2/url?u=https-3A__evil.com_x&d=…         → https://evil.com/x
  https://urldefense.com/v3/__https://evil.com/x__;!!…                         → https://evil.com/x
  https://www.google.com/url?q=https://evil.com                                → https://evil.com
  https://good.com/out?r=aHR0cHM6Ly9ldmlsLmNvbQ==  (base64)                     → https://evil.com
  https://good.com/go/https://evil.com                                         → https://evil.com
  https://www.google.com/amp/s/evil.com/doc                (Google AMP, 28/11)  → https://evil.com/doc
  https://www.bing.com/ck/a?…&u=a1aHR0cHM6Ly9ldmlsLmNvbQ   (Bing: "a1" + base64) → https://evil.com
Works for any service: every ?parameter, the path and the #part are checked for a hidden link.

find_hidden_links(real_address) → [written inner links]

Called by:  link_list.py - LinkList.hidden_links, for every http/https link
Uses:       nothing of ours (Python's built-in urllib and base64)
"""

import base64
import re
from urllib.parse import parse_qsl, unquote, urlsplit

EMBEDDED_LINK = re.compile(r"(?:https?|ftp)://[^\s<>\"']+", re.IGNORECASE)
LOOKS_LIKE_LINK = re.compile(r"^(?:(?:https?|ftp)://|//|www\.)", re.IGNORECASE)
LOOKS_LIKE_BASE64 = re.compile(r"^[A-Za-z0-9+/_\-]{12,}={0,2}$")
GOOGLE_HOST = re.compile(r"(?:^|\.)google\.(?:[a-z]{2,3}|co\.[a-z]{2}|com\.[a-z]{2})$")
GOOGLE_AMP = re.compile(r"^/amp/(s/)?([^/?#]+\.[^/?#]+(?:[/?#].*)?)$")
PROOFPOINT_V3 = re.compile(r"/v3/__(.+?)__;([A-Za-z0-9_\-]*)")
PROOFPOINT_RUN_LENGTHS = {c: i + 2 for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_")}


def find_hidden_links(real) -> list[str]:
    if real.scheme not in ("http", "https"):
        return []
    try:
        parts = urlsplit(real.url)
    except ValueError:
        return []

    found = []
    host = real.host_ascii

    # Services with their own coding: read them exactly, and skip the general search.
    if host.endswith("urldefense.proofpoint.com") and parts.path.startswith("/v2/"):
        for name, value in parse_qsl(parts.query):
            if name == "u":
                found.append(unquote(value.replace("-", "%").replace("_", "/")))
    if host.endswith("urldefense.com"):
        inner = read_proofpoint_v3(real.url)
        if inner:
            found.append(inner)
    if GOOGLE_HOST.search(host):
        amp = GOOGLE_AMP.match(parts.path)
        if amp:                                   # /amp/s/site/page → https://site/page (no s → http)
            found.append(("https://" if amp.group(1) else "http://") + amp.group(2))
    if host == "bing.com" or host.endswith(".bing.com"):
        for name, value in parse_qsl(parts.query):
            if name == "u" and value.startswith("a1"):
                found += links_in_value(value[2:])

    if not found:
        for _name, value in parse_qsl(parts.query, keep_blank_values=False):
            found += links_in_value(value)
        for piece in (parts.path, parts.fragment):
            decoded = unquote(unquote(piece))
            found += [match.group() for match in EMBEDDED_LINK.finditer(decoded)]

    unique = []
    for link in found:
        link = link.strip()
        if link and link != real.url and link not in unique:
            unique.append(link)
    return unique


def links_in_value(value: str) -> list[str]:
    value = value.strip()
    for candidate in (value, unquote(value)):  # some services encode twice
        if LOOKS_LIKE_LINK.match(candidate):
            return [candidate]
    if LOOKS_LIKE_BASE64.match(value):
        try:
            decoded = base64.urlsafe_b64decode(value.replace("+", "-").replace("/", "_") + "==").decode("utf-8")
        except Exception:
            return []
        if LOOKS_LIKE_LINK.match(decoded):
            return [decoded]
    return [match.group() for match in EMBEDDED_LINK.finditer(value)]


def read_proofpoint_v3(url: str) -> str | None:
    """Proofpoint v3 replaces some characters with * and keeps them, base64-coded, after "__;"."""
    match = PROOFPOINT_V3.search(url)
    if not match:
        return None
    inner, coded = match.group(1), match.group(2)
    if "*" not in inner:
        return inner
    try:
        characters = iter(base64.urlsafe_b64decode(coded + "==").decode("utf-8"))

        def put_back(token):
            if token.group() == "*":
                return next(characters)
            length = PROOFPOINT_RUN_LENGTHS[token.group()[-1]]
            return "".join(next(characters) for _ in range(length))

        return re.sub(r"\*\*.|\*", put_back, inner)
    except Exception:
        return inner  # still shows the website, with * where characters were
