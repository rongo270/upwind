"""THE REFRESH of the list of known sites (data/known-sites.txt): the owners of Tranco's top 100,000 sites.
Run by the full refresh (build_domain_list.py - it already has Tranco in hand), or alone:
  python -m domain_lists.build_known_sites        (from backend/ - downloads only Tranco, ~10 MB)
The file's format:
  # the header: the date, the count, the source
  atlassian.com                one owner per line (registrable domain, ASCII / xn--), sorted A to Z
Made under a new name first, then swapped in - never half a file. What it is for: known_sites.py.

Called by:  build_domain_list.py (write_known_sites), you (main)
Uses:       download_sources.py, read_sources.py, known_sites.py (KNOWN_SITES_FILE),
            ../risk_common/owner_domain.py
"""

import datetime
import os
import sys
from pathlib import Path

from domain_lists.download_sources import SOURCES, TRANCO_ID_URL, DownloadError, download, download_source
from domain_lists.known_sites import KNOWN_SITES_FILE
from domain_lists.read_sources import read_ranked_zip
from risk_common.owner_domain import owner_parts

KNOWN_TOP = 100_000   # the owners of the top 100,000 sites count as well known


def known_site_names(ranks: dict[str, int]) -> list[str]:
    owners = set()
    for name, rank in ranks.items():
        if rank <= KNOWN_TOP:
            parts = owner_parts(name)
            # a registrable name itself: not a host under it (www.…), not a bare shared ending (co.uk, github.io)
            if parts and parts.owner == name and parts.name != parts.ending:
                owners.add(name)
    return sorted(owners)


def write_known_sites(names: list[str], built_on: str, tranco_id: str, path: Path = KNOWN_SITES_FILE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_name(path.name + ".new")
    try:
        with open(new, "w", encoding="ascii", newline="\n") as file:
            file.write("# Mail Detector - the list of known sites. Made by ./dev/update-domain-lists.sh - don't edit it by hand.\n")
            file.write(f"# built on: {built_on}\n")
            file.write(f"# the owners of the top {KNOWN_TOP:,} sites of Tranco list {tranco_id} (https://tranco-list.eu)\n")
            file.write(f"# names: {len(names):,} - used only to TRUST a sender (backend/domain_lists/known_sites.py)\n")
            for name in names:
                file.write(name + "\n")
        os.replace(new, path)
    finally:
        new.unlink(missing_ok=True)


def main() -> int:
    tranco = next(source for source in SOURCES if source.kind == "ranks")
    print("Refreshing the list of known sites (Tranco) …")
    try:
        ranks, skipped = read_ranked_zip(download_source(tranco))
        tranco_id = download(TRANCO_ID_URL).decode("ascii", "replace").strip()[:20]
    except (DownloadError, ValueError) as error:
        print(f"FAILED: {error}. The old list (if any) is kept.")
        return 1
    names = known_site_names(ranks)
    write_known_sites(names, datetime.date.today().isoformat(), tranco_id)
    print(f"Written: backend/domain_lists/data/{KNOWN_SITES_FILE.name} - {len(names):,} known sites "
          f"({KNOWN_SITES_FILE.stat().st_size / 1e6:.1f} MB, Tranco list {tranco_id}; {skipped:,} lines skipped)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
