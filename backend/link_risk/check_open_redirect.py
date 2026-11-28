"""Check: a link that goes THROUGH a search engine's redirect to another site - a way to hide where it goes.
  medium  redirectToOtherSite   goes through {service}'s redirect to {site}
The link shows google.com or bing.com (sites every filter trusts), but the click lands on the attacker's site:
  https://www.google.com/amp/s/sharedocs-viewer.net/doc/88124        → sharedocs-viewer.net
  https://www.bing.com/ck/a?…&u=a1aHR0cHM6Ly9…  (base64)             → hilan-online.net
Real emails practically never send you through these two. (Google's /url?q= is left out: Google's own
notifications use it - a comment in a Google Doc with a link.) The hidden link is found by
../link_finding/unwrap_redirects.py and judged by itself too; if IT is risky, this link gets its level anyway
(score_links.py - hidesRiskyLink). This sign is for the hidden link that looks innocent.

Called by:  score_links.py
Uses:       ../risk_common/owner_domain.py, ../risk_common/risk_levels.py
"""

import re
from urllib.parse import urlsplit

from risk_common.owner_domain import owner_parts
from risk_common.risk_levels import finding

REDIRECTS = [
    ("Google AMP", re.compile(r"(?:^|\.)google\.[a-z.]+$"), re.compile(r"^/amp/")),
    ("Bing", re.compile(r"(?:^|\.)bing\.com$"), re.compile(r"^/ck/a")),
]


def check_open_redirect(link: dict, context) -> list[dict]:
    if link["scheme"] not in ("http", "https"):
        return []
    host = link.get("hostAscii") or ""
    path = urlsplit(link["realUrl"]).path
    service = next((name for name, hosts, paths in REDIRECTS if hosts.search(host) and paths.match(path)), None)
    if not service:
        return []
    own = owner_parts(host)
    for inner in context.hidden_inside(link):
        parts = owner_parts(inner.get("hostAscii"))
        if parts and own and parts.owner != own.owner:
            return [finding("redirectToOtherSite", "medium", service=service, site=parts.owner)]
    return []
