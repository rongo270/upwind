"""Check: is the whole message a PICTURE that links to another site?  (its words can't be read - on purpose)
  medium  textOnlyInPicture   the message is a picture with almost no text, and it links to {site}
An attacker writes the "message" INTO a picture (or a QR code), so no wording check can read it, and makes the
picture a link (evade1, bad37 in test-mails). A real newsletter that is mostly pictures comes from a WELL-KNOWN
sender and links to its own site or a known click tracker - the same tests as the trusted sender
(../verdict/trust.py: is_well_known, is_consistent) - so it is left alone. An attacker's own new domain linking
to itself is not well known, so it counts. The grade already says "not checked: text inside pictures" (../verdict/coverage.py); this makes
the picture-and-a-foreign-link case count as a warning sign of the WORDING part.
  add_picture_sign(result, message) → adds the finding to result["wording"] (and its level), in place
Called by:  ../email_parsing/split_email.py (after the reader view - then the pictures are known)
Uses:       ../verdict/coverage.py (is_mostly_pictures), ../verdict/trust.py (clickable_web_links, is_consistent,
            is_well_known),
            ../sender_risk/sender_addresses.py, ../risk_common/owner_domain.py, ../risk_common/risk_levels.py
"""

from risk_common.owner_domain import owner_parts
from risk_common.risk_levels import decide_level, finding, sort_findings
from sender_risk.sender_addresses import read_sender_addresses
from verdict.coverage import is_mostly_pictures
from verdict.trust import clickable_web_links, is_consistent, is_well_known


def add_picture_sign(result: dict, message) -> None:
    if not is_mostly_pictures(result):
        return
    senders = read_sender_addresses(message).from_list
    sender_parts = senders[0].parts if senders else None
    well_known = is_well_known(sender_parts)
    for link in clickable_web_links(result):
        if well_known and is_consistent(link, sender_parts):
            continue
        parts = owner_parts(link.get("hostAscii"))
        wording = result["wording"]
        wording["reasons"] = sort_findings(wording["reasons"] + [
            finding("textOnlyInPicture", "medium", site=parts.owner if parts else link.get("hostAscii", "?"))])
        wording["level"] = decide_level(wording["reasons"])
        return
