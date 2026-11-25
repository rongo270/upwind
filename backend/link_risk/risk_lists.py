"""Reads the editable lists in data/ — once, then keeps them in memory.

  .txt files:  one item per line, "#" starts a comment (shorteners.txt, free_hosting.txt, …)
  .json files: brands.json, file_endings.json

Called by:  the check_*.py files, file_name_risk.py, recipient_company.py
Uses:       nothing of ours
"""

import json
from functools import cache
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"


@cache
def read_list(file_name: str) -> frozenset[str]:
    items = set()
    for line in (DATA_DIR / file_name).read_text("utf-8").splitlines():
        item = line.split("#", 1)[0].strip().lower()
        if item:
            items.add(item)
    return frozenset(items)


@cache
def read_json(file_name: str):
    return json.loads((DATA_DIR / file_name).read_text("utf-8"))


def ends_with_any(host: str, endings: frozenset[str]) -> str | None:
    """Which list item this web address is, or ends with ("evil.github.io" → "github.io")."""
    labels = host.lower().split(".")
    for start in range(len(labels)):
        candidate = ".".join(labels[start:])
        if candidate in endings:
            return candidate
    return None
