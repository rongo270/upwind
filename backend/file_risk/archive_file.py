"""What is inside a ZIP file - only the LIST of names is read; nothing is unpacked or run.
(ZIPs inside the ZIP are opened too, up to MAX_ZIP_DEPTH levels.)

  inspect_archive(data) → ArchiveFacts
     programs     names inside that are programs / double extensions   "docs.zip › invoice.pdf.exe"
     risky        disk images or documents with macros inside          "files.zip › setup.iso"
     locked       a password-protected file inside ("the password is 1234" - so scanners can't look)
     too_many     more than MAX_ZIP_ENTRIES files: not opened
     too_deep     ZIPs inside ZIPs deeper than MAX_ZIP_DEPTH
     broken       it says ZIP but can't be read
     names        every name inside (office_file.py uses them)
RAR and 7z can't be opened without extra packages - the name check already calls them archives.

Called by:  inspect_file.py
Uses:       zip_reading.py, file_type.py, ../risk_common/file_name_risk.py, ../email_parsing/limits.py
"""

from dataclasses import dataclass, field

from email_parsing.limits import MAX_ZIP_DEPTH
from file_risk.file_type import real_type
from file_risk.zip_reading import is_locked, open_zip, read_inner
from risk_common.file_name_risk import file_name_findings

PROGRAM_CODES = {"doubleExtension", "programFile"}
INSIDE = " › "


@dataclass
class ArchiveFacts:
    names: list = field(default_factory=list)
    programs: list = field(default_factory=list)
    risky: list = field(default_factory=list)
    locked: bool = False
    too_many: bool = False
    too_deep: bool = False
    broken: bool = False


def inspect_archive(data: bytes, facts: ArchiveFacts | None = None, path: str = "", depth: int = 1) -> ArchiveFacts:
    facts = facts or ArchiveFacts()
    zip_file, problem = open_zip(data)                    # → zip_reading.py
    facts.too_many |= problem == "tooManyFiles"
    facts.broken |= problem == "broken"
    if zip_file is None:
        return facts

    for info in zip_file.infolist():
        name = info.filename
        shown = path + name
        if depth == 1:
            facts.names.append(name)
        facts.locked |= is_locked(info)
        codes = {item["code"] for item in file_name_findings(name.rsplit("/", 1)[-1])}   # → file_name_risk.py
        if codes & PROGRAM_CODES:
            facts.programs.append(shown)
        elif "riskyFile" in codes or "diskImageFile" in codes:
            facts.risky.append(shown)
        elif "archiveFile" in codes or name.lower().endswith(".zip"):
            open_inner_zip(zip_file, info, facts, shown, depth)
    return facts


def open_inner_zip(zip_file, info, facts: ArchiveFacts, shown: str, depth: int):
    if depth >= MAX_ZIP_DEPTH:
        facts.too_deep = True
        return
    inner = read_inner(zip_file, info)                    # → zip_reading.py (safe against zip bombs)
    if inner and real_type(inner) == "zip":
        inspect_archive(inner, facts, shown + INSIDE, depth + 1)
