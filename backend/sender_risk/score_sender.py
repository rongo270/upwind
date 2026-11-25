"""The main file of the sender check: is the sender who they say they are?

    score_sender(message, all_headers) → {"level": "high", "reasons": [finding, …]}

The facts are read ONCE (SenderFacts) and every check gets them:
  check_authentication.py  SPF / DKIM / DMARC — failed, missing, or a fake "pass"
  check_display_name.py    the name vs. the address ("PayPal" <service@paypa1.com>)
  check_sender_domain.py   the From domain itself (look-alikes, other alphabets, free mail)
  check_reply_paths.py     where replies and bounces go (Reply-To, Return-Path, Sender)
  check_fake_reply.py      "RE:" with no earlier email · invisible characters in the subject
Plus here: an unreadable From (medium) · two "From:" lines (medium — a trick to fool DMARC) ·
two addresses in one From (weak).
The level uses the SAME rules as links (../risk_common/risk_levels.py):
any strong finding → high · 2 different medium → high · 1 medium → medium · otherwise low.
A check that crashes is logged and skipped — the scan always finishes.

Called by:  ../email_parsing/split_email.py
Uses:       the check_*.py files, sender_addresses.py, ../email_parsing/auth_results.py,
            ../risk_common/brand_match.py (all_brands), ../risk_common/risk_levels.py
"""

import logging
from dataclasses import dataclass

from email_parsing.auth_results import AuthDetails, read_auth_details
from risk_common.brand_match import all_brands
from risk_common.risk_levels import decide_level, finding, sort_findings
from sender_risk.check_authentication import check_authentication
from sender_risk.check_display_name import check_display_name
from sender_risk.check_fake_reply import check_fake_reply
from sender_risk.check_reply_paths import check_reply_paths
from sender_risk.check_sender_domain import check_sender_domain
from sender_risk.sender_addresses import Address, SenderAddresses, read_sender_addresses

CHECKS = [check_authentication, check_display_name, check_sender_domain, check_reply_paths, check_fake_reply]
log = logging.getLogger(__name__)


@dataclass
class SenderFacts:
    addresses: SenderAddresses
    auth: AuthDetails
    brands: list
    subject: str
    header_names: frozenset

    @property
    def sender(self) -> Address | None:
        """The From address that is checked — the first one."""
        return self.addresses.from_list[0] if self.addresses.from_list else None

    def has_header(self, name: str) -> bool:
        return name.lower() in self.header_names


def score_sender(message, all_headers: list[dict]) -> dict:
    facts = SenderFacts(
        addresses=read_sender_addresses(message),        # → sender_addresses.py
        auth=read_auth_details(all_headers),              # → ../email_parsing/auth_results.py
        brands=all_brands(all_headers),                   # → ../risk_common/brand_match.py
        subject=next((h["value"] for h in all_headers if h["name"].lower() == "subject"), ""),
        header_names=frozenset(h["name"].lower() for h in all_headers),
    )
    findings = address_problems(facts)
    for check in CHECKS:
        try:
            findings += check(facts)
        except Exception:
            log.exception("sender check %s failed", check.__name__)
            findings.append(finding("checkCouldNotRun", "weak", check=check.__name__))   # → the grade lists it
    findings = sort_findings(findings)
    return {"level": decide_level(findings), "reasons": findings}


def address_problems(facts: SenderFacts) -> list[dict]:
    found = []
    sender = facts.sender
    if not sender or not sender.parts:
        found.append(finding("senderUnreadable", "medium", address=sender.address if sender else ""))
    if facts.addresses.from_headers > 1:
        found.append(finding("twoFromHeaders", "medium"))
    elif len(facts.addresses.from_list) > 1:
        found.append(finding("twoFromAddresses", "weak", address=facts.addresses.from_list[1].address))
    return found
