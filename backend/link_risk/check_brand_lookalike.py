"""Check: a link that IMITATES a well-known brand or the recipient's own company.

1. its web address — the shared rules in ../risk_common/brand_match.py
   (paypa1.com, paypal.co, paypall.com, paypal-verify.com, upw1nd.io …)
2. only if the address itself is fine: the brand named in the PATH of a site that isn't the brand's
     medium  brandInPath     evil.com/paypal/login

Called by:  score_links.py
Uses:       ../risk_common/brand_match.py, ../risk_common/owner_domain.py
"""

import re
from urllib.parse import unquote, urlsplit

from risk_common.brand_match import contains_brand, domain_findings, is_owned_by
from risk_common.owner_domain import owner_parts
from risk_common.risk_levels import finding


def check_brand_lookalike(link: dict, context) -> list[dict]:
    parts = owner_parts(link.get("hostAscii"))
    if not parts:
        return []
    found = domain_findings(parts, context.brands)  # → ../risk_common/brand_match.py
    if found:
        return found
    return brand_in_path(link, parts, context.brands)


def brand_in_path(link: dict, parts, brands: list[dict]) -> list[dict]:
    if link["scheme"] not in ("http", "https"):
        return []
    path = unquote(urlsplit(link["realUrl"]).path).lower()
    tokens = [token for token in re.split(r"[^a-z0-9]+", path) if token]
    for brand in brands:
        if is_owned_by(parts, brand):
            continue
        for word in brand["words"]:
            if path and contains_brand(word, path.replace("-", ""), tokens, word in brand.get("commonWords", ())):
                return [finding("brandInPath", "medium", brand=brand["name"])]
    return []
