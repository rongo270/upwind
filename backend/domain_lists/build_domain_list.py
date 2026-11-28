"""THE REFRESH: downloads the lists and makes ONE plain text file - run by ./dev/update-domain-lists.sh.

  1. download Phishing.Database (THE BAD LIST), Tranco (THE GOOD LIST: the 1 million most visited sites) and
     Cisco Umbrella (only its good hostnames)                                 → download_sources.py, read_sources.py
  2. THE SAFETY FILTER - the good lists test every "bad" name (never_bad_because); it is left out when it is
       a top site               itself one of the top 100,000 sites            gravatar.com, pastebin.com
       a brand's own            under a brand's own domain (brands.json)      docs.google.com, l.instagram.com
       a busy real hostname     in Umbrella's top 100,000 hostnames           mc.yandex.ru, p.liadm.com
       a top site's service     www. / mail. / cdn. … right under a top site  www.bigsite.example
     Everything else stays - also a customer's page on a big platform (my-page.weebly.com,
     x.000webhostapp.com): the platform is famous, the page isn't. (Measured 27/11/2026: 392,063 bad names →
     321 left out. Leaving out everything under a top site would lose ~47,000 real phishing pages.)
                                                                                             apply_safety_filter
  3. the softer sites: a bad WHOLE site (shop.example / www.shop.example) whose owner is fairly well known
     (Tranco 100,001 - 1,000,000) keeps that rank on its line → "High", not "Very High"    known_site_ranks
     (Measured 27/11/2026: 268 names.)
  4. KEEP ONE (Ron's idea): a name is left out when a name above it (the same owner) is on the list too -
     the lookup checks the name above anyway: 0046.paypal-merchant.ru → paypal-merchant.ru.
     Never under a softer site: there the page's own line keeps it Very High.  (6,281 names)   drop_covered
  6. (after 5) write data/known-sites.txt too - the owners of Tranco's top 100,000, used only to TRUST a
     sender (build_known_sites.py, known_sites.py)
  5. write data/bad-domains.txt (write_list_file): made under a new name first, then swapped in - never half
     a file. Its format:
       # the header: the date, the counts, the licenses
       0-amazon.weebly.com                    a bad name - one per line, each name once
       hacked-shop.example 250000             a softer site: + its owner's place in Tranco
     sorted A to Z - the lookup's phone-book search needs it (look_up_domain.py).
The good lists are used only here, then thrown away. The file is in git (~11 MB) and goes into the Docker
box with backend/, so both servers read the same list. Without the file the app still works - the grade
then says "not checked: the list of known bad sites".

  python -m domain_lists.build_domain_list        (from backend/ - the refresh command does this)

Called by:  ../../dev/update-domain-lists.sh, ../tests/conftest.py (make_list, write_list_file - a tiny fake list)
Uses:       download_sources.py, read_sources.py, look_up_domain.py (LIST_FILE), build_known_sites.py,
            ../risk_common/owner_domain.py (suffix_list - who owns a name), ../risk_common/risk_lists.py (brands.json)
"""

import collections
import datetime
import ipaddress
import os
import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from domain_lists.download_sources import (BAD_LIST_NAME, PHISHING_DATABASE_LICENSE, SOURCES, TRANCO_ID_URL,
                                           DownloadError, download, download_source)
from domain_lists.build_known_sites import known_site_names, write_known_sites
from domain_lists.look_up_domain import LIST_FILE
from domain_lists.read_sources import read_domain_lines, read_ranked_zip
from risk_common.owner_domain import suffix_list
from risk_common.risk_lists import COMMON_DATA, read_json

TOP_SITES = 100_000          # the top 100,000: never "bad" · a whole site after them on the list: the softer High
# The first part of a name that is a big site's OWN service (www.bigsite.example), not a customer's page.
SERVICE_NAMES = {"www", "m", "mobile", "mail", "webmail", "login", "accounts", "account", "auth", "sso", "id",
                 "docs", "drive", "sites", "storage", "cdn", "static", "assets", "img", "images", "media",
                 "api", "app", "apps", "support", "help", "forms", "click", "links", "link", "go", "l", "t"}
SHOW_DROPPED = 6             # how many left-out names the report shows for each reason


@dataclass
class MadeList:
    names: set[str]                  # what goes into the file: the bad names
    known: dict[str, int]            # the softer sites: name → its owner's place in Tranco
    dropped: dict[str, list[str]]    # the safety filter: why → the real sites it left out
    covered: list[str]               # KEEP ONE: the names a name above already covers


def owner_of(name: str) -> str:
    """Who owns a name (login.shop.co.uk → shop.co.uk). An IP address is its own owner."""
    try:
        ipaddress.ip_address(name)
        return name
    except ValueError:
        return suffix_list().privatesuffix(name) or name


@cache
def brand_domains() -> frozenset:
    """Every brand's OWN domain in brands.json (google.com, paypal.com …), read once. Only the exact domains:
    "any country ending" (amazon.org.bz) is not trusted here - a real phishing domain looked like that.
    (Country sites like google.co.il are top sites anyway.)"""
    return frozenset(domain for brand in read_json(COMMON_DATA / "brands.json")["brands"] for domain in brand["domains"])


def never_bad_because(name: str, ranks: dict[str, int], busy_hosts: dict[str, int]) -> str | None:
    owner = owner_of(name)
    if ranks.get(name, TOP_SITES + 1) <= TOP_SITES:
        return "a top site"
    if owner in brand_domains():
        return "a brand's own"
    if busy_hosts.get(name, TOP_SITES + 1) <= TOP_SITES:
        return "a busy real hostname"
    first, _, rest = name.partition(".")
    if rest == owner and first in SERVICE_NAMES and ranks.get(owner, TOP_SITES + 1) <= TOP_SITES:
        return "a top site's service"
    return None


def make_list(bad_names: set[str], ranks: dict[str, int], busy_hosts: dict[str, int]) -> MadeList:
    """Steps 2-4: the safety filter, the softer sites, keep one."""
    names, dropped = apply_safety_filter(bad_names, ranks, busy_hosts)
    known = known_site_ranks(names, ranks)
    kept, covered = drop_covered(names, known)
    return MadeList(kept, known, dropped, covered)


def apply_safety_filter(bad_names: set[str], ranks: dict[str, int],
                        busy_hosts: dict[str, int]) -> tuple[set[str], dict[str, list[str]]]:
    """→ (the bad names that stay, {why: [the real sites left out]})"""
    names, dropped = set(), collections.defaultdict(list)
    for name in sorted(bad_names):
        why = never_bad_because(name, ranks, busy_hosts)
        if why:
            dropped[why].append(name)
        else:
            names.add(name)
    return names, dict(dropped)


def known_site_ranks(names: set[str], ranks: dict[str, int]) -> dict[str, int]:
    """The bad WHOLE sites (shop.example, www.shop.example) whose owner is in Tranco after the top 100,000."""
    known = {}
    for name in names:
        owner = owner_of(name)
        rank = ranks.get(owner)
        if name in (owner, "www." + owner) and rank is not None and rank > TOP_SITES:
            known[name] = rank
    return known


def names_above(name: str) -> list[str]:
    """login.secure.evil.example → [secure.evil.example, evil.example] - never past the owner (the same
    names the lookup tries: look_up_domain.names_to_check). An IP address has none."""
    owner = owner_of(name)
    labels = name.split(".")
    above = (".".join(labels[start:]) for start in range(1, len(labels)))
    return [higher for higher in above if higher == owner or higher.endswith("." + owner)]


def drop_covered(names: set[str], known: dict[str, int]) -> tuple[set[str], list[str]]:
    """KEEP ONE: a name whose name above is on the list adds nothing - unless a softer site is above it
    (its own line keeps it Very High)."""
    kept, covered = set(), []
    for name in sorted(names):
        above = [higher for higher in names_above(name) if higher in names]
        if above and not any(higher in known for higher in above):
            covered.append(name)
        else:
            kept.add(name)
    return kept, covered


def list_header(made: MadeList, built_on: str, tranco_id: str) -> list[str]:
    dropped = sum(len(names) for names in made.dropped.values())
    return ["Mail Detector - the list of known bad sites. Made by ./dev/update-domain-lists.sh - don't edit it by hand.",
            f"built on: {built_on}",
            f"each line: a bad name from {BAD_LIST_NAME} - and only for a fairly well-known site, its place among",
            f"  the 1 million most visited sites (Tranco list {tranco_id})",
            f"names: {len(made.names):,} - left out: {dropped:,} real sites (the safety filter), "
            f"{len(made.covered):,} covered by a name above",
            "sorted A to Z: the app searches it like a phone book",
            "",
            "Tranco (https://tranco-list.eu) - used for the ranks only.",
            f"{BAD_LIST_NAME} (https://github.com/Phishing-Database/Phishing.Database):",
            *PHISHING_DATABASE_LICENSE.splitlines()]


def write_list_file(made: MadeList, built_on: str, tranco_id: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_name(path.name + ".new")
    try:
        with open(new, "w", encoding="ascii", newline="\n") as file:
            for line in list_header(made, built_on, tranco_id):
                file.write(f"# {line}".rstrip() + "\n")
            for name in sorted(made.names):
                file.write(f"{name} {made.known[name]}\n" if name in made.known else f"{name}\n")
        os.replace(new, path)             # swapped in at once - the app never sees half a file
    finally:
        new.unlink(missing_ok=True)       # a failure: the old list stays as it was


def download_everything() -> tuple[set[str], dict[str, int], dict[str, int]]:
    found = {}
    for source in SOURCES:
        print(f"  {source.name}: downloading …", flush=True)
        data = download_source(source)
        names, skipped = read_domain_lines(data) if source.kind == "bad" else read_ranked_zip(data)
        found[source.kind] = names
        print(f"  {source.name}: {len(names):,} names ({skipped:,} unreadable lines skipped)")
    return found["bad"], found["ranks"], found["busy"]


def main() -> int:
    print(f"Refreshing the list of known bad sites ({BAD_LIST_NAME}, tested with Tranco + Cisco Umbrella) …")
    try:
        bad_names, ranks, busy_hosts = download_everything()
        tranco_id = download(TRANCO_ID_URL).decode("ascii", "replace").strip()[:20]
    except (DownloadError, ValueError) as error:
        print(f"FAILED: {error}. The old list (if any) is kept.")
        return 1

    made = make_list(bad_names, ranks, busy_hosts)
    write_list_file(made, datetime.date.today().isoformat(), tranco_id, LIST_FILE)
    write_known_sites(known_site_names(ranks), datetime.date.today().isoformat(), tranco_id)   # → build_known_sites.py

    print(f"\nThe safety filter left out {sum(len(names) for names in made.dropped.values()):,} 'bad' names that are real:")
    for why, names in sorted(made.dropped.items()):
        print(f"  {why:22} {len(names):6,}  e.g. {', '.join(sorted(names, key=len)[:SHOW_DROPPED])}")
    print(f"KEEP ONE left out {len(made.covered):,} names a name above already covers, "
          f"e.g. {', '.join(made.covered[:3])}")
    print(f"ONE list: {len(made.names):,} bad names, {len(made.known):,} softer sites with their rank "
          f"(Tranco list {tranco_id})")
    print(f"Written: backend/domain_lists/data/{LIST_FILE.name} ({LIST_FILE.stat().st_size / 1e6:.1f} MB - in git)")
    print("Next: restart the app on the Mac; commit the file; terraform apply puts it into the box.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
