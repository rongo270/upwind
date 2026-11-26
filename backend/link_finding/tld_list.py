"""The official list of web-address endings (com, il, zip, рф, ישראל …) from IANA.

Used to recognise addresses written without http:// - "paypal-secure.com/login" is a link,
"report.pdf" is not (there is no ".pdf" ending).
We use the copy that comes with URLExtract (updated with every URLExtract release), and add
the readable form of the non-English endings (xn--p1ai → рф), so "пример.рф" is found too.

Called by:  find_links_in_text.py - is_real_ending (finder 5: addresses without http://)
Uses:       the list file inside the urlextract package, and idna (xn--… → readable)
"""

from functools import cache
from importlib import resources

import idna


@cache
def top_level_domains() -> frozenset[str]:
    text = resources.files("urlextract").joinpath("data/tlds-alpha-by-domain.txt").read_text("utf-8")
    endings = set()
    for line in text.splitlines():
        ending = line.strip().lower()
        if not ending or ending.startswith("#"):
            continue
        endings.add(ending)
        if ending.startswith("xn--"):
            try:
                endings.add(idna.decode(ending))
            except idna.IDNAError:
                pass
    return frozenset(endings)


def is_real_ending(label: str) -> bool:
    return label.lower() in top_level_domains()
