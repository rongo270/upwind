"""The main file of the attachment check: is each file dangerous?

    score_files(message, files, inspected) → adds "risk": {"level", "reasons"} to every file in the list

  check_file_name.py   the NAME: double extension, programs, direction flips, disk images, archives
  check_real_type.py   the REAL type (first bytes) vs. the name: a program disguised as a PDF
  check_inside.py      what is INSIDE: macros, downloads, scripts, hidden programs, fake login pages,
                       locked ZIPs … (read once by inspect_file.py — never saved, opened or run)
One rule here: a LOCKED archive is reported as "locked" only — not also as "an archive" — so a
password-protected ZIP stays Medium (Ron's choice: HR and banks send payslips this way).
The level uses the SAME rules as everything else (../risk_common/risk_levels.py):
any strong finding → high · 2 different medium → high · 1 medium → medium · otherwise low.
A check that crashes is logged and skipped — the scan always finishes.

Called by:  ../email_parsing/split_email.py
Uses:       the check_*.py files, inspect_file.py (InspectedFiles), ../email_parsing/read_attachments.py
            (file_parts — the same files, in the same order), ../risk_common/risk_levels.py
"""

import logging

from email_parsing.parse_warnings import ParseWarnings
from email_parsing.read_attachments import file_parts
from file_risk.check_file_name import check_file_name
from file_risk.check_inside import check_inside
from file_risk.check_real_type import check_real_type
from risk_common.risk_levels import decide_level, finding, sort_findings

CHECKS = [check_file_name, check_real_type, check_inside]
log = logging.getLogger(__name__)


def score_files(message, files: list[dict], inspected) -> None:
    parts = file_parts(message, ParseWarnings())   # the files again, same order (problems were reported already)
    for file, part in zip(files, parts):
        facts = inspected.get(part, file["name"])  # → inspect_file.py (read once)
        findings = []
        for check in CHECKS:
            try:
                findings += check(facts)
            except Exception:
                log.exception("file check %s failed", check.__name__)
                findings.append(finding("checkCouldNotRun", "weak", check=check.__name__))   # → the grade lists it
        if any(item["code"] == "lockedArchive" for item in findings):
            findings = [item for item in findings if item["code"] != "fileIsArchive"]
        findings = sort_findings(findings)
        file["risk"] = {"level": decide_level(findings), "reasons": findings}
