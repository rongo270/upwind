"""THE KNOWN SITES: is a web address's owner one of the 100,000 most visited sites in the world (Tranco)?
  is_known_site(parts) → True / False      (parts = ../risk_common/owner_domain.py owner_parts(host))

Used only to TRUST, never to call something bad:
  - ../verdict/trust.py      the trusted-sender discount is only for a well-known sender (atlassian.com,
                             docusign.net, leumi.co.il) - an attacker's brand-new domain with a real DMARC isn't one
  - ../link_risk/check_brand_lookalike.py   your company's name in a link's path on a well-known site
                             (github.com/orvanta/…) is your company's own page there, not a trick
A customer's page on a famous platform stays unknown: the owner of x.azurewebsites.net is x.azurewebsites.net
(the Public Suffix List says so), not azurewebsites.net.

The list is ONE plain text file, data/known-sites.txt - made by the refresh (build_known_sites.py), in git,
1.4 MB, sorted A to Z. It is read into memory once EXACTLY AS IT IS and searched like a phone book - the same
way as the list of bad sites (look_up_domain.py LoadedList): ~2 MB per app copy (as a Python set it was 14 MB).
A missing or broken file is logged once; then nothing is "known" and only the brands' own domains
(brands.json) are trusted.

Called by:  ../verdict/trust.py, ../link_risk/check_brand_lookalike.py
Uses:       look_up_domain.py (LoadedList - the phone-book search)
"""

import logging
import threading
from pathlib import Path

from domain_lists.look_up_domain import LoadedList

KNOWN_SITES_FILE = Path(__file__).parent / "data" / "known-sites.txt"

log = logging.getLogger("mail_detector.domain_lists")
_lock = threading.Lock()
_loaded: dict[Path, LoadedList | None] = {}


def is_known_site(parts) -> bool:
    if not parts or not parts.owner.isascii():
        return False
    known = known_sites()
    return known is not None and known.find(parts.owner) is not None


def known_sites(path: Path = KNOWN_SITES_FILE) -> LoadedList | None:
    if path not in _loaded:
        with _lock:
            if path not in _loaded:
                _loaded[path] = read_known_sites(path)
    return _loaded[path]


def read_known_sites(path: Path) -> LoadedList | None:
    try:
        return LoadedList(path.read_bytes())        # → look_up_domain.py: checks it is whole, ASCII and dated
    except (OSError, ValueError, TypeError) as error:
        log.warning("The list of known sites couldn't be read (%s) - only the brands' own domains are trusted",
                    type(error).__name__)
        return None
