"""Check: tricks in how the address is written. Most were already found while reading the link
(the "notes" from ../link_finding/real_address.py) — here they become findings.

  strong:  IP written in disguise (3232235777) · a fake site before @ (paypal.com@evil.xyz)
           hidden characters inside the link · a name written in disguise (%65, full-width, \\)
           a clickable javascript: link · a clickable data: page
  medium:  an IP address instead of a name · user@site (the part before @ is ignored)
  weak:    written without http:// · broken on purpose (hxxp) · tracking pixel · wrapper / hidden
           link · email / phone link   (shown as notes)

Called by:  score_links.py
Uses:       risk_levels.py, ../link_finding/tld_list.py
"""

import ipaddress

from link_finding.tld_list import is_real_ending
from risk_common.risk_levels import finding

WEAK_NOTES = {
    "noScheme": "writtenWithoutScheme",
    "defanged": "defangedLink",
    "trackingPixel": "trackingPixel",
    "wrapper": "hidesAnotherLink",
    "hiddenInside": "hiddenInsideLink",
    "email": "emailLink",
    "phone": "phoneLink",
}


def check_address_tricks(link: dict, context) -> list[dict]:
    notes = set(link["notes"])
    host = link.get("host") or ""
    found = []

    if "ipAddress" in notes:
        if "ipTrick" in notes:
            found.append(finding("ipDisguised", "strong", written=link["url"], address=host))
        elif is_own_network(host):
            found.append(finding("ownNetworkIp", "medium", address=host))
        else:
            found.append(finding("ipAddress", "medium", address=host))

    if "atSign" in notes:
        before = (link.get("beforeAt") or "").strip()
        if looks_like_a_site(before):
            found.append(finding("fakeSiteBeforeAt", "strong", before=before, real=host))
        else:
            found.append(finding("atSign", "medium", before=before, real=host))

    if "hiddenCharacters" in notes:
        found.append(finding("hiddenCharacters", "strong"))
    if "disguisedHost" in notes:
        found.append(finding("disguisedName", "strong", name=host))

    if context.is_clickable(link):
        if "javascript" in notes:
            found.append(finding("javascriptLink", "strong"))
        if "dataLink" in notes and not link["realUrl"].lower().startswith("data:image/"):
            found.append(finding("dataPageLink", "strong"))

    for note, code in WEAK_NOTES.items():
        if note in notes:
            found.append(finding(code, "weak"))
    return found


def is_own_network(host: str) -> bool:
    try:
        return ipaddress.ip_address(host.strip("[]")).is_private
    except ValueError:
        return False


def looks_like_a_site(text: str) -> bool:
    """"paypal.com" or "www.paypal.com" before the @ — not "user" or "user:password"."""
    text = text.split(":", 1)[0].lower().strip(".")
    labels = text.split(".")
    return len(labels) >= 2 and all(labels) and is_real_ending(labels[-1])
