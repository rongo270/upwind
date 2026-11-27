"""Turns each downloaded list into clean names - the downloads are UNTRUSTED text, so every line is checked.

  read_domain_lines(data)   Phishing.Database: one domain per line            → {"login.evil.example", …}
  read_ranked_zip(data)     Tranco / Umbrella: a ZIP with "rank,name" lines   → {"google.com": 1, …}
A name is kept only if it is a plain web address (letters, digits, "-", "_", dots; xn--… for other alphabets)
or an IP address. Everything is lower case, without the end dot. Bad lines are counted, never kept.
Every reader gives back (what it read, how many lines it skipped).

Called by:  build_domain_list.py
Uses:       ../email_parsing/limits.py
"""

import csv
import io
import ipaddress
import re
import zipfile

from email_parsing.limits import MAX_LIST_UNPACKED_BYTES

DOMAIN = re.compile(r"^(?=.{1,253}$)(?:[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]{1,59})$")


def clean_name(text: str) -> str | None:
    """A domain or an IP address in one simple form - or None when it is neither."""
    name = text.strip().lower().rstrip(".")
    if name.startswith("[") and name.endswith("]"):
        name = name[1:-1]
    try:
        return str(ipaddress.ip_address(name))
    except ValueError:
        pass
    if not name.isascii():
        try:
            name = name.encode("idna").decode("ascii")
        except UnicodeError:
            return None
    return name if DOMAIN.match(name) else None


def read_domain_lines(data: bytes) -> tuple[set[str], int]:
    names, skipped = set(), 0
    for line in data.decode("utf-8", "replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name = clean_name(line)
        if name:
            names.add(name)
        else:
            skipped += 1
    return names, skipped


def read_ranked_zip(data: bytes) -> tuple[dict[str, int], int]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        inner = next((item for item in archive.infolist() if item.filename.endswith(".csv")), None)
        if inner is None:
            raise ValueError("no .csv file inside the ZIP")
        if inner.file_size > MAX_LIST_UNPACKED_BYTES:
            raise ValueError("the file inside the ZIP is too big - refused")
        text = archive.read(inner).decode("utf-8", "replace")
    ranks, skipped = {}, 0
    for row in csv.reader(text.splitlines()):
        name = clean_name(row[1]) if len(row) == 2 and row[0].isdigit() else None
        if name:
            ranks.setdefault(name, int(row[0]))      # the same name twice: the better rank stays
        else:
            skipped += 1
    return ranks, skipped
