"""THE MAIN FILE for link risk: gives every link a level (low / medium / high) and its reasons.

  score_links(links, all_headers) - adds "risk" to every link of the Links list:
      link["risk"] = {"level": "high", "reasons": [finding, …]}     (strongest reasons first)

1. runs every check on every link - each check is one file (check_*.py)
2. decides the level from what they found (risk_levels.py)
3. a link that HIDES other links (Safe Links, redirects, data: pages, javascript:) gets the level
   of the worst link it hides - clicking it leads there
A check that crashes on a strange link is logged and skipped: the scan never breaks because of it.
Nothing here uses the internet (the list of known bad sites is a local file - check_bad_list.py).

Called by:  ../email_parsing/split_email.py
Uses:       the check_*.py files, ../risk_common/risk_levels.py, ../risk_common/brand_match.py (all_brands)
"""

import logging

from email_parsing.limits import MAX_UNWRAP_DEPTH
from link_risk.check_address_tricks import check_address_tricks
from link_risk.check_alphabets import check_alphabets
from link_risk.check_bad_list import check_bad_list
from link_risk.check_brand_lookalike import check_brand_lookalike
from link_risk.check_file_link import check_file_link
from link_risk.check_open_redirect import check_open_redirect
from link_risk.check_risky_places import check_risky_places
from link_risk.check_text_mismatch import check_text_mismatch
from risk_common.brand_match import all_brands
from risk_common.risk_levels import decide_level, finding, is_more_risky, sort_findings, strength_of_level

logger = logging.getLogger("mail_detector.link_risk")

CHECKS = [
    check_bad_list,
    check_address_tricks,
    check_file_link,
    check_alphabets,
    check_brand_lookalike,
    check_risky_places,
    check_text_mismatch,
    check_open_redirect,
]

# Places where a reader can CLICK the link (not pictures, scripts or CSS inside the HTML).
CLICKABLE_PLACES = {"text", "htmlLink", "htmlForm", "htmlRedirect", "htmlComment", "header", "fileLink"}


class RiskContext:
    """What a check may need besides the link itself."""

    def __init__(self, links: list[dict], brands: list[dict]):
        self.brands = brands
        self.inside = {}   # a link's real address → the links hidden inside it
        for link in links:
            if link["insideOf"]:
                self.inside.setdefault(link["insideOf"], []).append(link)

    def is_clickable(self, link: dict) -> bool:
        return any(place["where"] in CLICKABLE_PLACES for place in link["foundIn"])

    def hidden_inside(self, link: dict, depth: int = 0) -> list[dict]:
        """Every link hidden inside this one - and inside those (redirect chains)."""
        found = []
        for inner in self.inside.get(link["realUrl"], []):
            found.append(inner)
            if depth < MAX_UNWRAP_DEPTH:
                found += self.hidden_inside(inner, depth + 1)
        return found


def score_links(links: list[dict], all_headers: list[dict]) -> None:
    brands = all_brands(all_headers)  # → ../risk_common/brand_match.py (brands.json + the recipient's company)
    context = RiskContext(links, brands)

    for link in links:
        found = []
        for check in CHECKS:
            try:
                found += check(link, context)
            except Exception:
                logger.exception("Link check %s failed on a link - skipped", check.__name__)
                found.append(finding("checkCouldNotRun", "weak", check=check.__name__))   # → the grade lists it
        link["risk"] = {"level": decide_level(found), "reasons": sort_findings(found)}  # → risk_levels.py

    pass_risk_to_wrappers(links)


def pass_risk_to_wrappers(links: list[dict]) -> None:
    """Safe Links hiding a dangerous link is dangerous too. Repeated for wrappers inside wrappers.
    The wrapper always NAMES a risky hidden link ("hides link #5, which is high risk"), even when it
    is already that risky by itself - so the reader knows which link to look at."""
    number_of = {link["realUrl"]: number for number, link in enumerate(links)}
    for _ in range(MAX_UNWRAP_DEPTH):
        changed = False
        for number, link in enumerate(links):
            wrapper_number = number_of.get(link["insideOf"]) if link["insideOf"] else None
            inner_level = link["risk"]["level"]
            if wrapper_number is None or inner_level == "low":
                continue
            wrapper = links[wrapper_number]
            reason = finding("hidesRiskyLink", strength_of_level(inner_level), number=number + 1, level=inner_level)
            if reason not in wrapper["risk"]["reasons"]:
                wrapper["risk"]["reasons"] = sort_findings([reason, *wrapper["risk"]["reasons"]])
                changed = True
            if is_more_risky(inner_level, wrapper["risk"]["level"]):
                wrapper["risk"]["level"] = inner_level
                changed = True
        if not changed:
            break
