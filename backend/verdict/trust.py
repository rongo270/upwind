"""The ONE way the grade can go down (Ron's choice): a TRUSTED, CONSISTENT sender lowers the WORDING one level.
A real raffle's "you won" High → Medium; a password reset you asked for Medium → Low.

All of these must be true:
  1. DMARC confirmed the From domain, in results written by YOUR mail server ("senderConfirmed")
  2. the sender part has no warning signs at all
  3. no link and no file has warning signs
  4. every clickable web link goes to the sender's own site, a well-known brand's site (brands.json —
     e.g. the footer's Facebook / LinkedIn links), or a known mail / click-tracking service
  5. the wording doesn't ask for card / ID / bank data (never lowered — grade_rules.NEVER_LOWERED)
Why it can't be abused:
  a fake "dmarc=pass" isn't confirmed (1) · an attacker's own look-alike domain with a real DMARC already has a
  strong sender sign (2) · a hacked real account that links to the attacker's site fails (4).

  is_trusted(result, areas) → True / False

Called by:  score_email.py
Uses:       grade_rules.py, ../risk_common/ (owner_domain, brand_match, risk_lists),
            ../link_risk/score_links.py (CLICKABLE_PLACES), ../sender_risk/sender_lists.py (sending_service)
"""

from pathlib import Path

from link_risk.score_links import CLICKABLE_PLACES
from risk_common.brand_match import is_owned_by
from risk_common.owner_domain import owner_parts
from risk_common.risk_lists import COMMON_DATA, ends_with_any, read_json, read_list
from sender_risk.sender_lists import sending_service
from verdict.grade_rules import NEVER_LOWERED, at_least

CLICK_TRACKING = Path(__file__).parents[1] / "link_risk" / "data" / "click_tracking.txt"


def is_trusted(result: dict, areas: dict) -> bool:
    sender = result.get("sender") or {}
    confirmed = next((r for r in sender.get("reasons", []) if r["code"] == "senderConfirmed"), None)
    if not confirmed or sender.get("level") != "low":
        return False
    if at_least(areas["links"].level, "medium") or at_least(areas["files"].level, "medium"):
        return False
    if any(reason["code"] in NEVER_LOWERED for reason in (result.get("wording") or {}).get("reasons", [])):
        return False
    sender_parts = owner_parts(confirmed["values"].get("domain", ""))
    return bool(sender_parts) and all(is_consistent(link, sender_parts) for link in clickable_web_links(result))


def clickable_web_links(result: dict) -> list[dict]:
    return [link for link in result.get("links") or []
            if link.get("scheme") in ("http", "https") and any(p["where"] in CLICKABLE_PLACES for p in link["foundIn"])]


def is_consistent(link: dict, sender_parts) -> bool:
    host = link.get("hostAscii") or ""
    parts = owner_parts(host)
    if not parts:
        return False                      # an IP address — never "the sender's own site"
    if parts.owner == sender_parts.owner:
        return True
    if any(is_owned_by(parts, brand) for brand in read_json(COMMON_DATA / "brands.json")["brands"]):
        return True
    return bool(sending_service(host) or ends_with_any(host, read_list(CLICK_TRACKING)))
