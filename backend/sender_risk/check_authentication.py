"""Check: did the sender PROVE who they are?  (SPF / DKIM / DMARC - read by ../email_parsing/auth_results.py)

  SPF    is the sending server allowed to send for this domain?
  DKIM   is the email signed, and unchanged since?
  DMARC  does the domain in "From" - the one the reader sees - match what SPF/DKIM proved?

  strong  allAuthFailed          SPF failed, no DKIM pass, DMARC failed - nothing proves the sender
  medium  dmarcFail · spfFail · dkimFail
  medium  dmarcOtherDomain       DMARC checked another domain than the From the reader sees
                                 (the two-From-addresses trick)
  weak    spfSoftfail · authNotSetUp · noAuthResults · authUnconfirmed (a "pass" we couldn't confirm)
  weak    sentViaMailingList     mailing lists change emails, so DMARC can fail innocently
  weak    signedBySendingService DMARC failed, but a known sending service (Mailgun …) signed it
  weak    senderConfirmed        DMARC passed for the From domain - it really sent the email
          (a LOOK-ALIKE domain can pass too - that's why the domain checks still run)
Worst case: an attacker adds "List-Id" to look like a mailing list. So a mailing list only turns
"all failed" from strong into medium - it never makes a failure disappear.

Called by:  score_sender.py
Uses:       ../risk_common/owner_domain.py, ../risk_common/risk_levels.py, sender_lists.py
"""

from risk_common.owner_domain import owner_parts
from risk_common.risk_levels import finding
from sender_risk.sender_lists import sending_service

NOT_SET_UP = {None, "none", "neutral"}


def check_authentication(facts) -> list[dict]:
    auth = facts.auth
    if auth.trust == "none":
        return [finding("noAuthResults", "weak")]

    found = []
    if auth.ignored_passes:
        found.append(finding("authUnconfirmed", "weak", writer=auth.writer or "?",
                             results=", ".join(name.upper() for name in auth.ignored_passes)))
    from_domain = facts.sender.domain if facts.sender else ""
    shown = auth.dmarc_domain or from_domain or "?"
    mailing_list = facts.has_header("list-id")

    if auth.dmarc == "fail" and auth.spf in ("fail", "softfail") and auth.dkim != "pass":
        if not mailing_list:
            return found + [finding("allAuthFailed", "strong", domain=shown)]
        return found + [finding("dmarcFail", "medium", domain=shown), finding("sentViaMailingList", "weak")]

    if auth.dmarc == "fail":
        found.append(finding("dmarcFail", "medium", domain=shown))
        if mailing_list:
            found.append(finding("sentViaMailingList", "weak"))
        service = next((s for s in map(sending_service, auth.dkim_domains) if s), None)
        if service:
            found.append(finding("signedBySendingService", "weak", service=service))
    if auth.spf == "fail":
        found.append(finding("spfFail", "medium", domain=auth.spf_domain or from_domain or "?"))
    elif auth.spf == "softfail":
        found.append(finding("spfSoftfail", "weak"))
    if auth.dkim == "fail" and not mailing_list:   # a mailing list breaks signatures innocently
        found.append(finding("dkimFail", "medium"))

    if auth.spf in NOT_SET_UP and auth.dkim in NOT_SET_UP and auth.dmarc in NOT_SET_UP and not auth.ignored_passes:
        found.append(finding("authNotSetUp", "weak"))

    if auth.dmarc == "pass" and from_domain:
        if auth.dmarc_domain and not same_owner(auth.dmarc_domain, from_domain):
            found.append(finding("dmarcOtherDomain", "medium", checked=auth.dmarc_domain, shown=from_domain))
        elif auth.trust == "confirmed":
            found.append(finding("senderConfirmed", "weak", domain=from_domain))
    return found


def same_owner(first: str, second: str) -> bool:
    if first == second:
        return True
    first_parts, second_parts = owner_parts(first), owner_parts(second)
    return bool(first_parts and second_parts) and first_parts.owner == second_parts.owner
