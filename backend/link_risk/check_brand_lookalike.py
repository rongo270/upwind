"""Check: a link that IMITATES a well-known brand or the recipient's own company.

1. its web address - the shared rules in ../risk_common/brand_match.py
   (paypa1.com, paypal.co, paypall.com, paypal-verify.com, upw1nd.io …)
2. only if the address itself is fine: the brand named in the PATH of a site that isn't the brand's
     medium  brandInPath     evil.com/paypal/login
   A KNOWN tracker / safe-link service (data/click_tracking.txt, data/safe_link_services.txt) only sends you on
   to the link it hides - so that hidden link is cut out of its path first (it is judged by itself, and passes
   its risk up):  awstrack.me/L0/https://chromewebstore.google.com/… is not "Google named on another site".
   Any OTHER site keeps the whole path: evil-shop.example/https://www.paypal.com/signin shows evil-shop's own
   page, so it stays Medium.
   YOUR company's name in the path of a WELL-KNOWN site (../domain_lists/known_sites.py) is your company's own
   page there - github.com/orvanta/route-planner - not a trick (28/11/2026: good1 in test-mails).

Called by:  score_links.py
Uses:       ../risk_common/brand_match.py, ../risk_common/owner_domain.py, ../risk_common/risk_lists.py,
            ../domain_lists/known_sites.py,
            data/click_tracking.txt, data/safe_link_services.txt
"""

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from domain_lists.known_sites import is_known_site
from risk_common.brand_match import contains_brand, domain_findings, is_owned_by
from risk_common.owner_domain import owner_parts
from risk_common.risk_levels import finding
from risk_common.risk_lists import ends_with_any, read_list

LINK_DATA = Path(__file__).parent / "data"


def check_brand_lookalike(link: dict, context) -> list[dict]:
    parts = owner_parts(link.get("hostAscii"))
    if not parts:
        return []
    found = domain_findings(parts, context.brands)  # → ../risk_common/brand_match.py
    if found:
        return found
    return brand_in_path(link, parts, context)


def brand_in_path(link: dict, parts, context) -> list[dict]:
    if link["scheme"] not in ("http", "https"):
        return []
    path = unquote(urlsplit(link["realUrl"]).path).lower()
    if is_known_wrapper(link["hostAscii"]):
        path = without_hidden_links(path, context.hidden_inside(link))
    tokens = [token for token in re.split(r"[^a-z0-9]+", path) if token]
    known_site = is_known_site(parts)
    for brand in context.brands:
        if is_owned_by(parts, brand) or (brand.get("isRecipient") and known_site):
            continue
        for word in brand["words"]:
            if path and contains_brand(word, path.replace("-", ""), tokens, word in brand.get("commonWords", ())):
                return [finding("brandInPath", "medium", brand=brand["name"])]
    return []


def is_known_wrapper(host: str) -> bool:
    """A newsletter click tracker (SES, SendGrid …) or a safe-link service (Proofpoint, Safe Links)."""
    return bool(ends_with_any(host, read_list(LINK_DATA / "click_tracking.txt"))
                or ends_with_any(host, read_list(LINK_DATA / "safe_link_services.txt")))


def without_hidden_links(path: str, hidden: list[dict]) -> str:
    """The path with every hidden link's text cut out. Decoded once more first - the same way
    ../link_finding/unwrap_redirects.py read it when it found the hidden link. A hidden link that isn't
    found word for word stays in, so its brand is still seen: at worst a false alarm, never a miss."""
    path = unquote(path)
    for inner in hidden:
        path = path.replace(inner["url"].lower(), " ")
    return path
