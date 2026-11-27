"""Check: is the link's site on the list of known bad sites (Phishing.Database)?

  strong  onBadList            → Very High by itself        login.evil.example (on the list)
  strong  onBadListKnownSite   → High (a well-known site - maybe hacked and cleaned since)
Every link with a host is checked - also pictures and scripts: an email that loads anything from a known
bad site is a bad sign. The list is local (one plain text file, in the box) - no internet is used.

Called by:  score_links.py
Uses:       ../domain_lists/bad_list_findings.py
"""

from domain_lists.bad_list_findings import bad_list_findings


def check_bad_list(link: dict, context) -> list[dict]:
    return bad_list_findings(link.get("hostAscii"))
