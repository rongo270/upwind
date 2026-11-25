"""Who OWNS a web address — using the Public Suffix List (package: publicsuffixlist).

The list knows the endings that many owners SHARE, so the owner is the part just before them:
  login.paypal.com   → owner paypal.com        (name "paypal", ending "com", subdomains ["login"])
  shop.co.uk         → owner shop.co.uk        (not "co.uk" — thousands of companies share it)
  evil.github.io     → owner evil.github.io    (github.io is shared by all GitHub users)
The list comes inside the package (updated 24 Nov 2026) — no internet is used.

owner_parts(host) → OwnerParts, or None for an IP address / empty host

Called by:  check_alphabets.py, check_brand_lookalike.py, check_risky_places.py,
            check_text_mismatch.py, recipient_company.py
Uses:       publicsuffixlist (outside package), ../link_finding/real_address.py (to_readable)
"""

import ipaddress
from dataclasses import dataclass
from functools import cache

from publicsuffixlist import PublicSuffixList

from link_finding.real_address import to_readable


@dataclass(frozen=True)
class OwnerParts:
    owner: str            # "paypal.com"          (as the browser asks for it: xn--… for other alphabets)
    name: str             # "paypal"              (the owner without the shared ending)
    ending: str           # "com", "co.uk", "github.io"
    subdomains: tuple     # ("login",)
    readable_name: str    # the name in its own alphabet ("аpple", not "xn--pple-43d")


@cache
def suffix_list() -> PublicSuffixList:
    return PublicSuffixList()   # the copy inside the package


@cache
def owner_parts(host: str | None) -> OwnerParts | None:
    if not host or host.startswith("["):
        return None
    host = host.lower().rstrip(".")
    try:
        ipaddress.ip_address(host)
        return None             # an IP address has no owner name
    except ValueError:
        pass

    ending = suffix_list().publicsuffix(host) or host.rsplit(".", 1)[-1]
    owner = suffix_list().privatesuffix(host) or host
    name = owner[: -len(ending) - 1] if owner.endswith("." + ending) else owner
    subdomains = host[: -len(owner) - 1].split(".") if host.endswith("." + owner) else []
    return OwnerParts(
        owner=owner,
        name=name,
        ending=ending,
        subdomains=tuple(part for part in subdomains if part),
        readable_name=to_readable(name),
    )
