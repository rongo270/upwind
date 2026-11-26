"""Reads the editable lists of the risk checks - once, then keeps them in memory.

Each folder keeps its own lists in its data/ folder:
  risk_common/data/   shared by every check: brands.json, free_mail.txt, security_words.txt, confusables.txt
  link_risk/data/     only for links: shorteners.txt, free_hosting.txt, risky_endings.txt …
  sender_risk/data/   only for the sender: sending_services.txt, team_words.txt …

  read_list(COMMON_DATA / "free_mail.txt")   .txt: one item per line, "#" starts a comment
  read_json(COMMON_DATA / "brands.json")

Called by:  every risk check (link_risk/, sender_risk/), and the other risk_common files
Uses:       nothing of ours
"""

import json
from functools import cache
from pathlib import Path

COMMON_DATA = Path(__file__).parent / "data"


@cache
def read_list(path: Path) -> frozenset[str]:
    items = set()
    for line in path.read_text("utf-8").splitlines():
        item = line.split("#", 1)[0].strip().lower()
        if item:
            items.add(item)
    return frozenset(items)


@cache
def read_json(path: Path):
    return json.loads(path.read_text("utf-8"))


def ends_with_any(host: str, endings: frozenset[str]) -> str | None:
    """Which list item this web address is, or ends with ("evil.github.io" → "github.io")."""
    labels = host.lower().split(".")
    for start in range(len(labels)):
        candidate = ".".join(labels[start:])
        if candidate in endings:
            return candidate
    return None
