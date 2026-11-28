"""Check: what is INSIDE the file?  (The facts come from inspect_file.py and its readers.)

Word / Excel / PowerPoint (office_file.py)
  strong  officeMacros           code that runs inside the document (macros)
  strong  remoteContent          downloads a template / object when opened ("template injection"): {address}
  strong  autoRunField           a DDE field that starts a program by itself
  strong  programInside          a program packed inside the document or the PDF: {name}
Old .doc / .xls / .ppt - the light check (old_office_file.py)
  medium  oldOfficeMacros        may contain macros
  medium  lockedDocument         password-protected - scanners can't look inside
PDF (pdf_file.py)
  strong  pdfJavaScript          code that runs inside the PDF reader
  strong  pdfLaunch              starts a program or opens a file
  medium  pdfFileInside          a file hidden inside the PDF: {name}   (a PROGRAM inside → programInside, strong)
  medium  pdfSendsForm           sends what you type to a server
  weak    pdfLocked              parts are locked, so they couldn't be checked
ZIP (archive_file.py)
  strong  programInArchive       a program inside: {name}
  medium  riskyFileInArchive     a disk image / a document with macros inside: {name}
  medium  lockedArchive          password-protected ("the password is 1234") - so scanners can't look inside
  medium  tooManyFilesInArchive  more files inside than we open
  medium  archiveTooDeep         ZIPs inside ZIPs inside ZIPs…
HTML / SVG (page_file.py)
  strong  fakeLoginPage          a password field - a login page sent as a file
  strong  scriptInPicture        an SVG picture with code in it
  medium  linkInPicture          an SVG picture that is a link - a "Play voicemail" button sent as a file (evade14)
  strong  buildsFileInPage       builds a file and downloads it ("HTML smuggling")
  strong  pageSendsYouAway       an HTML page whose code sends you to another site (window.location, a
                                 "refresh") - a file has no reason to do that but to get past web filters
  medium  pageRunsCode           code that hides the page: {words}
Any file
  weak    linksInFile            {count} links inside - they are in the Links tab
  weak    fileCantBeRead         broken: we couldn't look inside
  weak    fileNotFullyChecked    a safety limit was reached (a huge or "bomb" file) - the rest wasn't checked

Called by:  score_files.py
Uses:       ../risk_common/file_name_risk.py, ../risk_common/risk_levels.py
"""

from risk_common.file_name_risk import file_name_findings
from risk_common.risk_levels import finding

PROGRAM_CODES = {"doubleExtension", "programFile"}
MOST_NAMES_SHOWN = 3
# The code words of page_file.py that SEND you elsewhere (the rest only hide or rewrite the page).
SENDS_AWAY = {"window.location", "location.href", "location.replace", "http-equiv=\"refresh\"", "http-equiv='refresh'"}


def check_inside(facts) -> list[dict]:
    found = []
    if facts.office:
        found += office_findings(facts.office)
    if facts.old_office:
        if facts.old_office.macros:
            found.append(finding("oldOfficeMacros", "medium"))
        if facts.old_office.locked:
            found.append(finding("lockedDocument", "medium"))
    if facts.pdf:
        found += pdf_findings(facts.pdf)
    if facts.archive:
        found += archive_findings(facts.archive)
    if facts.page:
        found += page_findings(facts.page)
    if facts.links:
        found.append(finding("linksInFile", "weak", count=len(facts.links)))
    if facts.unreadable or (facts.archive and facts.archive.broken):
        found.append(finding("fileCantBeRead", "weak"))
    if (facts.pdf and facts.pdf.cut) or (facts.office and facts.office.cut):
        found.append(finding("fileNotFullyChecked", "weak"))
    return found


def office_findings(office) -> list[dict]:
    found = []
    if office.macros:
        found.append(finding("officeMacros", "strong"))
    if office.remote:
        found.append(finding("remoteContent", "strong", address=office.remote[0]))
    if office.auto_run:
        found.append(finding("autoRunField", "strong"))
    if office.programs:
        found.append(finding("programInside", "strong", name=names(office.programs)))
    return found


def pdf_findings(pdf) -> list[dict]:
    found = []
    if pdf.javascript:
        found.append(finding("pdfJavaScript", "strong"))
    if pdf.launch:
        found.append(finding("pdfLaunch", "strong"))
    programs = [name for name in pdf.files if {f["code"] for f in file_name_findings(name)} & PROGRAM_CODES]
    if programs:
        found.append(finding("programInside", "strong", name=names(programs)))
    elif pdf.files:
        found.append(finding("pdfFileInside", "medium", name=names(pdf.files)))
    if pdf.submits_form:
        found.append(finding("pdfSendsForm", "medium"))
    if pdf.locked:
        found.append(finding("pdfLocked", "weak"))
    return found


def archive_findings(archive) -> list[dict]:
    found = []
    if archive.programs:
        found.append(finding("programInArchive", "strong", name=names(archive.programs)))
    if archive.risky:
        found.append(finding("riskyFileInArchive", "medium", name=names(archive.risky)))
    if archive.locked:
        found.append(finding("lockedArchive", "medium"))
    if archive.too_many:
        found.append(finding("tooManyFilesInArchive", "medium"))
    if archive.too_deep:
        found.append(finding("archiveTooDeep", "medium"))
    return found


def page_findings(page) -> list[dict]:
    found = []
    if page.password_field:
        found.append(finding("fakeLoginPage", "strong"))
    if page.picture_script:
        found.append(finding("scriptInPicture", "strong"))
    elif page.picture_link:
        found.append(finding("linkInPicture", "medium"))
    if page.builds_file:
        found.append(finding("buildsFileInPage", "strong"))
    elif any(word in SENDS_AWAY for word in page.code_words):
        found.append(finding("pageSendsYouAway", "strong", words=", ".join(page.code_words[:MOST_NAMES_SHOWN])))
    elif page.code_words:
        found.append(finding("pageRunsCode", "medium", words=", ".join(page.code_words[:MOST_NAMES_SHOWN])))
    return found


def names(items: list[str]) -> str:
    shown = ", ".join(items[:MOST_NAMES_SHOWN])
    return shown + (f" (+{len(items) - MOST_NAMES_SHOWN})" if len(items) > MOST_NAMES_SHOWN else "")
