"""Is a FILE NAME dangerous?  Shared: used for links now, and for attachments later.

  invoice.pdf.exe   → doubleExtension (strong)  a harmless-looking ending hides a program
  setup.exe         → programFile (strong)      a program or script
  disk.iso          → riskyFile (medium)        disk images, documents with macros (.docm)
  photos.zip        → archiveFile (medium)      archives can hide anything inside
Dots and spaces at the very end are ignored, like Windows does ("invoice.exe." is an .exe).
The endings are listed in data/file_endings.json.

file_name_findings(name) → [finding, …]

Called by:  check_file_link.py   (later also the attachment checks)
Uses:       risk_lists.py, risk_levels.py
"""

from pathlib import Path

from risk_common.risk_levels import finding
from risk_common.risk_lists import read_json

LINK_DATA = Path(__file__).parent / "data"

MOST_ENDINGS = 4


def file_name_findings(name: str) -> list[dict]:
    cleaned = name.strip().rstrip(". \t").lower()
    pieces = [piece.strip() for piece in cleaned.split(".")]
    if len(pieces) < 2:
        return []
    endings = pieces[1:][-MOST_ENDINGS:]
    last = endings[-1]
    lists = read_json(LINK_DATA / "file_endings.json")
    hides_behind_harmless = len(endings) >= 2 and endings[-2] in lists["harmlessLooking"]

    if last in lists["programs"]:
        code = "doubleExtension" if hides_behind_harmless else "programFile"
        return [finding(code, "strong", file=name.strip())]
    if last in lists["diskImages"] or last in lists["macroDocuments"]:
        if hides_behind_harmless:
            return [finding("doubleExtension", "strong", file=name.strip())]
        return [finding("riskyFile", "medium", file=name.strip())]
    if last in lists["archives"]:
        return [finding("archiveFile", "medium", file=name.strip())]
    return []
