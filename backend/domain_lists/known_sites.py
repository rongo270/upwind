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
~1 MB, read into memory once (a set, ~10 MB per app copy). A missing file is logged once; then nothing is
"known" and only the brands' own domains (brands.json) are trusted.

Called by:  ../verdict/trust.py, ../link_risk/check_brand_lookalike.py
Uses:       nothing of ours (the parts come from ../risk_common/owner_domain.py)
"""

import logging
import threading
from pathlib import Path

KNOWN_SITES_FILE = Path(__file__).parent / "data" / "known-sites.txt"

log = logging.getLogger("mail_detector.domain_lists")
_lock = threading.Lock()
_loaded: dict[Path, frozenset] = {}


def is_known_site(parts) -> bool:
    return bool(parts) and parts.owner in known_sites()


def known_sites(path: Path = KNOWN_SITES_FILE) -> frozenset:
    if path not in _loaded:
        with _lock:
            if path not in _loaded:
                _loaded[path] = read_known_sites(path)
    return _loaded[path]


def read_known_sites(path: Path) -> frozenset:
    try:
        lines = path.read_text(encoding="ascii").splitlines()
    except (OSError, UnicodeDecodeError) as error:
        log.warning("The list of known sites couldn't be read (%s) - only the brands' own domains are trusted",
                    type(error).__name__)
        return frozenset()
    return frozenset(line.strip() for line in lines if line.strip() and not line.startswith("#"))
