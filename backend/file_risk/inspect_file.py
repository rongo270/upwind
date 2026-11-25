"""Reads ONE attachment once — what it really is and what is inside — in memory, never saved, opened or run.

  inspect_file(part, name) → FileFacts
     real_type   what its first bytes say it is (file_type.py)
     archive     ZIP: the names inside (archive_file.py)         ← also for Word / Excel, which are ZIPs
     office      Word / Excel / PowerPoint: macros, downloads, auto-run, hidden programs, links (office_file.py)
     old_office  .doc / .xls / .ppt: the light check (old_office_file.py)
     pdf         PDF: scripts, launch, hidden files, forms, links (pdf_file.py)
     page        HTML / SVG: fake login page, code in a picture, a file built in the page (page_file.py)
     links       the links INSIDE a PDF or Office file → the Links tab
     unreadable  a reader crashed on a broken file — logged, the scan goes on

  InspectedFiles — remembers each file's facts during one scan, so a file is read only ONCE:
     ../link_finding/find_links.py needs its links, score_files.py needs its risks.

Called by:  ../link_finding/find_links.py, score_files.py
Uses:       file_type.py, archive_file.py, office_file.py, old_office_file.py, pdf_file.py, page_file.py
"""

import logging
from dataclasses import dataclass, field

from file_risk.archive_file import ArchiveFacts, inspect_archive
from file_risk.file_type import expected_type, real_type
from file_risk.office_file import OfficeFacts, inspect_office, is_office
from file_risk.old_office_file import OldOfficeFacts, inspect_old_office
from file_risk.page_file import PageFacts, inspect_page
from file_risk.pdf_file import PdfFacts, inspect_pdf

log = logging.getLogger(__name__)


@dataclass
class FileFacts:
    name: str
    content_type: str
    real_type: str | None = None
    archive: ArchiveFacts | None = None
    office: OfficeFacts | None = None
    old_office: OldOfficeFacts | None = None
    pdf: PdfFacts | None = None
    page: PageFacts | None = None
    links: list = field(default_factory=list)
    unreadable: bool = False


class InspectedFiles:
    def __init__(self):
        self._facts = {}

    def get(self, part, name: str) -> FileFacts:
        key = id(part)
        if key not in self._facts:
            self._facts[key] = (part, inspect_file(part, name))   # keeps the part, so its id stays unique
        return self._facts[key][1]


def inspect_file(part, name: str) -> FileFacts:
    facts = FileFacts(name=name, content_type=part.get_content_type())
    if part.get_content_maintype() == "message" or part.is_multipart():
        return facts                                   # an attached email — listed, checked as a whole later
    try:
        data = part.get_payload(decode=True) or b""
        facts.real_type = real_type(data)                                   # → file_type.py
        read_inside(data, facts)
    except Exception:
        log.exception("could not read the attachment %r", name)
        facts.unreadable = True
    return facts


def read_inside(data: bytes, facts: FileFacts):
    kind = facts.real_type
    if kind == "zip":
        facts.archive = inspect_archive(data)                               # → archive_file.py
        if is_office(facts.archive.names):
            facts.office = inspect_office(data, facts.archive.names)        # → office_file.py
            facts.links = facts.office.links
    elif kind == "oldOffice":
        facts.old_office = inspect_old_office(data)                         # → old_office_file.py
    elif kind == "pdf":
        facts.pdf = inspect_pdf(data)                                       # → pdf_file.py
        facts.links = facts.pdf.links
    elif kind in ("html", "svg") or expected_type(facts.name) in ("html", "svg") or facts.content_type == "text/html":
        is_picture = kind == "svg" or expected_type(facts.name) == "svg" or facts.content_type == "image/svg+xml"
        facts.page = inspect_page(data, is_picture)                         # → page_file.py
