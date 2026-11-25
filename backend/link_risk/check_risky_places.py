"""Check: places on the web that attackers like — each one alone can also be innocent.

  medium:  a link shortener (bit.ly) — the destination is hidden           (clickable links only)
           free hosting / site or form builders (github.io, forms.gle …)   (clickable links only)
           login words on plain http                                       (clickable links only)
           an unusual port (https://site.com:8443)
  weak:    a risky ending (.xyz, .top …) · a very long name · many parts · many hyphens · plain http
The lists are in data/: shorteners.txt, free_hosting.txt, risky_endings.txt, security_words.txt.

Called by:  score_links.py
Uses:       owner_domain.py, risk_lists.py
"""

from urllib.parse import unquote, urlsplit

from risk_common.owner_domain import owner_parts
from risk_common.risk_levels import finding
from pathlib import Path

from risk_common.risk_lists import COMMON_DATA, ends_with_any, read_list

LINK_DATA = Path(__file__).parent / "data"

LONG_NAME = 50
MANY_PARTS = 5
MANY_HYPHENS = 3


def check_risky_places(link: dict, context) -> list[dict]:
    found = []
    host = (link.get("hostAscii") or "").lower()
    parts = owner_parts(host)
    clickable = context.is_clickable(link)

    if parts:
        if clickable and parts.owner in read_list(LINK_DATA / "shorteners.txt"):
            found.append(finding("shortener", "medium", service=parts.owner))
        hosting = ends_with_any(host, read_list(LINK_DATA / "free_hosting.txt"))
        if clickable and hosting:
            found.append(finding("freeHosting", "medium", service=hosting))
        last_ending = host.rsplit(".", 1)[-1]
        if last_ending in read_list(LINK_DATA / "risky_endings.txt"):
            found.append(finding("riskyEnding", "weak", ending="." + last_ending))
        if len(host) > LONG_NAME:
            found.append(finding("longName", "weak", length=len(host)))
        if len(host.split(".")) >= MANY_PARTS:
            found.append(finding("manyParts", "weak", parts=len(host.split("."))))
        if parts.readable_name.count("-") >= MANY_HYPHENS:   # readable: "xn--" doesn't count
            found.append(finding("manyHyphens", "weak", name=parts.readable_name))

    if link["scheme"] == "http" and clickable:
        word = login_word_in(host + unquote(urlsplit(link["realUrl"]).path).lower())
        if word:
            found.append(finding("loginOnHttp", "medium", word=word))
        else:
            found.append(finding("plainHttp", "weak"))

    if link["scheme"] in ("http", "https", "ftp"):
        port = urlsplit(link["realUrl"]).port   # normal ports were already removed (real_address.py)
        if port:
            found.append(finding("unusualPort", "medium", port=port))
    return found


def login_word_in(text: str) -> str | None:
    for word in sorted(read_list(COMMON_DATA / "security_words.txt"), key=len, reverse=True):
        if word in text:
            return word
    return None
