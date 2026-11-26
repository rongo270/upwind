"""The recipient's OWN company, treated like a brand - so a look-alike of it is caught.

An email to ron@upwind.io with a link to upw1nd.io → "looks like your own company" (a classic
trick against companies). The company comes from the To / Cc / Delivered-To headers.
Free mail providers (gmail.com, outlook.com … - data/free_mail.txt) are skipped: they are
nobody's company. Very short names (under 4 letters) are skipped too - too many false alarms.

recipient_brands(all_headers) → [{"name": "upwind.io", "words": ["upwind"], "domains": ["upwind.io"], "isRecipient": True}]

Called by:  brand_match.py (all_brands)
Uses:       owner_domain.py, risk_lists.py, ../link_finding/real_address.py (to_ascii)
"""

from email.utils import getaddresses

from link_finding.real_address import to_ascii
from risk_common.owner_domain import owner_parts
from risk_common.risk_lists import COMMON_DATA, read_list

RECIPIENT_HEADERS = {"to", "cc", "delivered-to", "x-original-to"}
SHORTEST_NAME = 4
MOST_COMPANIES = 5


def recipient_brands(all_headers: list[dict]) -> list[dict]:
    values = [h["value"] for h in all_headers if h["name"].lower() in RECIPIENT_HEADERS]
    companies = {}
    for _name, address in getaddresses(values)[:100]:
        if "@" not in address:
            continue
        domain = to_ascii(address.rsplit("@", 1)[1].strip().lower().rstrip("."))
        parts = owner_parts(domain)
        if not parts or parts.owner in read_list(COMMON_DATA / "free_mail.txt") or len(parts.name) < SHORTEST_NAME:
            continue
        companies[parts.owner] = {
            "name": parts.owner,
            "words": [parts.readable_name],
            "domains": [parts.owner],
            "isRecipient": True,
        }
    return list(companies.values())[:MOST_COMPANIES]
