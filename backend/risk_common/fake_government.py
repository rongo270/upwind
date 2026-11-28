"""Does a web address PRETEND to be an Israeli government site?  police-gov-il.online, gov-il-rishui.info
Every real Israeli government site ends in .gov.il (police.gov.il, gov.il, taxes.gov.il). Any OTHER address
that writes "gov.il" into its name is dressing up as one - government phishing (fines, tolls, license fees,
tax refunds) is one of the most common in Israel, and it names no brand, so the brand rules never see it:
  police-gov-il.online        "gov" + "il" inside the name                → pretends
  gov-il-rishui.info          the same at the start                       → pretends
  taxes.gov.il.refund.top     the real ending in the middle               → pretends
  mygovil-pay.com             "govil" inside a word                       → pretends
  police.gov.il, gov.il       really under gov.il                         → real
  governor.com, gov-ilan.com, govilan.com   "gov" + "il" inside a longer word → nothing
  pretends_government(parts) → True / False   (parts = owner_domain.py owner_parts(host))

Called by:  brand_match.py (domain_findings - so links and senders follow the same rule)
Uses:       nothing of ours
"""

import re

GOV_IL = re.compile(r"(?:^|[.\-])gov[.\-]il(?:[.\-]|$)|govil(?![a-z])")


def pretends_government(parts) -> bool:
    if not parts:
        return False
    host = ".".join((*parts.subdomains, parts.owner)).lower()
    if host == "gov.il" or host.endswith(".gov.il"):
        return False
    return bool(GOV_IL.search(host))
