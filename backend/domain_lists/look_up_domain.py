"""THE LOOKUP: is a web address on the list of known bad sites?

  look_up(host)  → Listing, or None (not on the list / no list installed)
     the host AND every name above it, up to its owner - the first one on the list wins:
       login.secure.evil.example → login.secure.evil.example, secure.evil.example, evil.example
     never higher than the owner: an entry "x.pages.dev" never makes every pages.dev page bad
  list_date()    → "27/11/2026" (the day of the refresh), or None when the list isn't installed

The list is ONE plain text file (data/bad-domains.txt - its format: build_domain_list.py), sorted A to Z,
one name per line. On the first scan it is read into memory ONCE, exactly as it is (~12 MB per app copy),
plus a small table of where each line starts. A lookup is a PHONE-BOOK search (bisect): open the middle
line - is the name before it or after it? - then the middle of that half, and so on: 19 steps find any name
among 400,000 (~6 µs a link). Nothing is ever changed, so all the threads of an app copy share it, no lock.
A missing or broken file is logged once - then every lookup says "not on the list" and the grade says the
list wasn't checked. DOMAIN_LIST_FILE (the tests' tiny fake list) picks another file.

Called by:  bad_list_findings.py, ../verdict/coverage.py (list_date), build_domain_list.py (LIST_FILE),
            known_sites.py (LoadedList - the list of known sites is searched the same way)
Uses:       ../risk_common/owner_domain.py
"""

import bisect
import datetime
import logging
import os
import threading
from array import array
from dataclasses import dataclass
from pathlib import Path

from risk_common.owner_domain import owner_parts

LIST_FILE = Path(__file__).parent / "data" / "bad-domains.txt"
DATE_LINE = b"# built on: "
log = logging.getLogger("mail_detector.domain_lists")

_lock = threading.Lock()   # only for the first load - two scans at once still read the file once
_loaded = {}               # the file's path → its LoadedList (None = missing or broken)


@dataclass(frozen=True)
class Listing:
    bad_name: str                  # the name on the list (the host itself or a name above it)
    known_site_rank: int | None    # only for a softer site: its owner's place in Tranco (250000)


class LoadedList:
    """The file in memory exactly as it is (`text`) + where each name's line starts (`starts`)."""

    def __init__(self, text: bytes):
        if not text.isascii():
            raise ValueError("not plain ASCII")                   # every name is ASCII (xn--…)
        self.text = text
        spot, built_on = 0, None
        while text.startswith(b"#", spot):                        # the header
            end = text.index(b"\n", spot)
            if text.startswith(DATE_LINE, spot):
                built_on = text[spot + len(DATE_LINE):end].decode("ascii")
            spot = end + 1
        self.date = datetime.date.fromisoformat(built_on).strftime("%d/%m/%Y")   # no date → TypeError: broken
        starts = array("I")                                       # 4 bytes a line
        while spot < len(text):
            starts.append(spot)
            spot = text.index(b"\n", spot) + 1                    # a last line with no end → ValueError: broken
        starts.append(len(text))                                  # where the last line ends
        self.starts = starts
        self.count = len(starts) - 1

    def line_at(self, number: int) -> bytes:
        return self.text[self.starts[number]:self.starts[number + 1] - 1]

    def name_at(self, number: int) -> bytes:
        start, end = self.starts[number], self.starts[number + 1] - 1
        space = self.text.find(b" ", start, end)
        return self.text[start:end if space == -1 else space]

    def find(self, name: str) -> list[str] | None:
        """The phone-book search → the rest of the name's line ([] / ["250000"]), or None when it isn't on it."""
        wanted = name.encode("ascii")
        number = bisect.bisect_left(range(self.count), wanted, key=self.name_at)
        if number == self.count or self.name_at(number) != wanted:
            return None
        return self.line_at(number).decode("ascii").split()[1:]


def list_file() -> Path:
    return Path(os.environ.get("DOMAIN_LIST_FILE") or LIST_FILE)


def names_to_check(host: str) -> list[str]:
    host = (host or "").lower().rstrip(".")
    if not host.isascii():
        return []                              # the list is all ASCII (xn--…) - a name it can't hold
    parts = owner_parts(host)
    if parts is None or not (host == parts.owner or host.endswith("." + parts.owner)):
        return [host] if host else []          # an IP address: only itself
    labels, owner_labels = host.split("."), parts.owner.count(".") + 1
    return [".".join(labels[start:]) for start in range(len(labels) - owner_labels + 1)]


def look_up(host: str) -> Listing | None:
    names = names_to_check(host)
    bad_list = loaded_list() if names else None
    if bad_list is None:
        return None
    for name in names:                         # the host first, then each name above it
        rest = bad_list.find(name)
        if rest is not None:
            rank = rest[0] if rest else ""
            return Listing(name, int(rank) if rank.isdigit() else None)
    return None


def list_date() -> str | None:
    bad_list = loaded_list()
    return bad_list.date if bad_list else None


def loaded_list() -> LoadedList | None:
    """The list, read on first use - once per app copy."""
    key = str(list_file())
    if key not in _loaded:
        with _lock:
            if key not in _loaded:
                _loaded[key] = _load(Path(key))
    return _loaded[key]


def _load(path: Path) -> LoadedList | None:
    if not path.is_file():
        log.warning("No list of known bad sites at %s - run ./dev/update-domain-lists.sh", path.name)
        return None
    try:
        return LoadedList(path.read_bytes())
    except (OSError, ValueError, TypeError):   # can't be read / no date / half a line (UnicodeError is a ValueError)
        log.exception("The list of known bad sites %s is broken - run ./dev/update-domain-lists.sh", path.name)
        return None
