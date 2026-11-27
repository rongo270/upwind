"""Check: the From DOMAIN itself - the same rules as for links, so both are judged alike.

  strong  brandLookAlike, brandWrongEnding, brandTypo, brandWithSecurityWord, yourCompanyLookAlike
          - e.g. service@paypa1.com, ceo@upw1nd.io             (../risk_common/brand_match.py)
  medium  brandNearTypo, brandInName                           - e.g. news@paypal-offers.example
  strong  mixedAlphabets, wholeNameLookAlike                   - e.g. pаypal.com (Cyrillic а)
  weak    otherAlphabet                                        (../risk_common/alphabets.py)
  weak    sentFromFreeMail     gmail.com, outlook.com … - fine for a person, a note only
  strong  onBadList            the domain is on a list of known bad sites → Very High by itself
          onBadListKnownSite   … but a well-known site (maybe hacked) → High   (../domain_lists/)
A free-mail domain itself is never a look-alike (gmail.com is Google's own).
A sending service names the company it sends for - jobs@northwind.comeet-notifications.com - so for
those, "mentions the brand in the name" is skipped (check_display_name.py notes "sent through … for …").
These findings use the link checks' codes, so each is marked  "about": "senderDomain"  - the page then
says WHAT looks like the brand: "Sender's domain: looks like PayPal …".

Called by:  score_sender.py
Uses:       ../risk_common/brand_match.py, ../risk_common/alphabets.py, ../risk_common/risk_levels.py,
            sender_lists.py, ../domain_lists/bad_list_findings.py
"""

from domain_lists.bad_list_findings import bad_list_findings
from risk_common.alphabets import host_alphabet_findings
from risk_common.brand_match import domain_findings
from risk_common.risk_levels import finding
from sender_risk.sender_lists import is_free_mail, sending_service

NORMAL_FOR_SERVICES = {"brandInName", "brandNearTypo"}


def check_sender_domain(facts) -> list[dict]:
    sender = facts.sender
    if not sender or not sender.parts:
        return []
    found = host_alphabet_findings(sender.readable_domain, sender.parts)  # → ../risk_common/alphabets.py
    brand_findings = domain_findings(sender.parts, facts.brands)          # → ../risk_common/brand_match.py
    if sending_service(sender.domain):
        brand_findings = [item for item in brand_findings if item["code"] not in NORMAL_FOR_SERVICES]
    listed = bad_list_findings(sender.domain)                             # → ../domain_lists/bad_list_findings.py
    found = [{**item, "about": "senderDomain"} for item in listed + found + brand_findings]
    if is_free_mail(sender):
        found.append(finding("sentFromFreeMail", "weak", provider=sender.parts.owner))
    return found
