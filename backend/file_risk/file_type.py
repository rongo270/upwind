"""What a file REALLY is - read from its first bytes ("magic bytes"), never from its name.

Every file type starts with fixed bytes (data/file_signatures.json):
    %PDF → PDF · PK → ZIP (also .docx .xlsx .pptx .jar) · D0 CF 11 E0 → old Office (.doc .xls, also .msi)
    MZ … PE → a Windows program · 7F ELF → a Linux program · ‰PNG → a PNG picture …
HTML and SVG have no fixed bytes, so their first characters are read ("<html", "<svg").

  real_type(data)      → "pdf" | "zip" | "windowsProgram" | … | None (unknown, e.g. plain text)
  expected_type(name)  → what the name's ending promises: "invoice.pdf" → "pdf", "a.docx" → "zip"
  family(type)         → pictures are one family: a .png that is really a JPEG is harmless
  is_program(type)     → does this type run?
  label(type)          → its name to show: "Windows program (EXE)"

Called by:  inspect_file.py, check_real_type.py, office_file.py (programs hidden inside)
Uses:       ../risk_common/risk_lists.py
"""

import struct
from functools import cache
from pathlib import Path

from risk_common.risk_lists import read_json

DATA = Path(__file__).parent / "data"
PAGE_SNIFF_BYTES = 2048
PE_OFFSET_AT = 0x3C


@cache
def signature_table() -> dict:
    table = read_json(DATA / "file_signatures.json")
    signatures = [(item["type"], bytes.fromhex(item["hex"]), item.get("offset", 0), item.get("searchFirst"))
                  for item in table["signatures"]]
    return {**table, "signatures": signatures}


def real_type(data: bytes) -> str | None:
    if is_windows_program(data):
        return "windowsProgram"
    for kind, magic, offset, search_first in signature_table()["signatures"]:
        if search_first:
            if magic in data[:search_first + len(magic)]:
                return kind
        elif data[offset:offset + len(magic)] == magic:
            return kind
    return page_type(data)


def is_windows_program(data: bytes) -> bool:
    """"MZ" alone could be text; a real Windows program also points (at byte 60) to a "PE" mark."""
    if data[:2] != b"MZ" or len(data) < PE_OFFSET_AT + 4:
        return False
    pe_at = struct.unpack_from("<I", data, PE_OFFSET_AT)[0]
    return data[pe_at:pe_at + 4] == b"PE\x00\x00" or pe_at < 64     # old DOS programs have no PE mark


def page_type(data: bytes) -> str | None:
    start = data[:PAGE_SNIFF_BYTES].lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    if b"<svg" in start:
        return "svg"
    if start.startswith((b"<!doctype html", b"<html", b"<head", b"<body", b"<script", b"<form")) or b"<html" in start:
        return "html"
    return None


def expected_type(name: str) -> str | None:
    ending = name.strip().rstrip(". ").rsplit(".", 1)
    return signature_table()["extensions"].get(ending[1].lower()) if len(ending) == 2 else None


def family(kind: str | None) -> str | None:
    return signature_table()["families"].get(kind, kind)


def is_program(kind: str | None) -> bool:
    return kind in signature_table()["programs"]


def label(kind: str | None) -> str:
    """"windowsProgram" → "Windows program (EXE)" - kept the same in English and Hebrew."""
    return signature_table()["labels"].get(kind, kind or "?")
