"""A LIGHT check of old Office files (.doc .xls .ppt — the format before 2007, "OLE").

Reading them properly needs an extra package (oletools). Instead we search the file for the marks
that macros and passwords leave in it (names inside the file are written in UTF-16):
  macros  "_VBA_PROJECT" (every macro project has it — not "Macros": a document may just mention the word)
  locked  "EncryptedPackage" / "EncryptionInfo" → a password-protected document (also new .docx files
          that were locked with a password are stored this way) — scanners can't look inside

  inspect_old_office(data) → OldOfficeFacts(macros, locked)

Called by:  inspect_file.py
Uses:       nothing of ours
"""

from dataclasses import dataclass

MACRO_MARKS = [mark.encode("utf-16-le") for mark in ("_VBA_PROJECT",)]
LOCKED_MARKS = [mark.encode("utf-16-le") for mark in ("EncryptedPackage", "EncryptionInfo")]


@dataclass
class OldOfficeFacts:
    macros: bool = False
    locked: bool = False


def inspect_old_office(data: bytes) -> OldOfficeFacts:
    return OldOfficeFacts(
        macros=any(mark in data for mark in MACRO_MARKS),
        locked=any(mark in data for mark in LOCKED_MARKS),
    )
