"""Check: is the attachment's NAME a trick?  (The same rule as for links: ../risk_common/file_name_risk.py)

  strong  doubleExtension   invoice.pdf.exe - a harmless-looking ending hides a program
  strong  fileIsProgram     setup.exe, run.js, report.lnk, page.hta
  strong  nameHidesEnding   an invisible direction flip: "invoice[U+202E]fdp.exe" SHOWS as "invoiceexe.pdf"
  strong  fileIsDiskImage   a disk image (.iso .img .vhd) - it opens like a folder and runs what's inside
  medium  fileIsRisky       a document with macros (.docm .xlsm)
  medium  fileIsArchive     .zip .rar .7z - an archive can hide anything
  weak    archiveNotOpened  .7z .rar … - we open only ZIP archives, so what's inside wasn't checked
                            (the grade lists it under "not checked": ../verdict/coverage.py)

Called by:  score_files.py
Uses:       ../risk_common/file_name_risk.py, ../risk_common/hidden_characters.py, ../risk_common/risk_levels.py
"""

from risk_common.file_name_risk import file_name_findings
from risk_common.hidden_characters import has_hidden_characters
from risk_common.risk_levels import finding

FILE_CODES = {"programFile": "fileIsProgram", "riskyFile": "fileIsRisky", "archiveFile": "fileIsArchive",
              "diskImageFile": "fileIsDiskImage"}
OPENED_ARCHIVES = ("zip", "zipx")   # ../file_risk/archive_file.py reads only these


def check_file_name(facts) -> list[dict]:
    found = []
    if has_hidden_characters(facts.name):
        found.append(finding("nameHidesEnding", "strong", file=facts.name))
    for item in file_name_findings(facts.name):                     # → ../risk_common/file_name_risk.py
        found.append({**item, "code": FILE_CODES.get(item["code"], item["code"])})
        if item["code"] == "archiveFile" and not facts.name.strip().lower().endswith(OPENED_ARCHIVES):
            found.append(finding("archiveNotOpened", "weak", file=facts.name))
    return found
