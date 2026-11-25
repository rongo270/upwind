"""What is inside a Word / Excel / PowerPoint file (.docx .xlsx .pptx and the macro versions; also .odt .ods).
They are ZIP files full of XML — read with Python's built-in zipfile, never opened in Office.

  inspect_office(data, names) → OfficeFacts
     macros       code that runs inside the document: vbaProject.bin, Excel 4.0 macro sheets, OpenOffice Basic
     remote       parts the document DOWNLOADS when opened — a remote template ("template injection"),
                  a remote object or frame: [the addresses]
     auto_run     DDE fields that start a program by themselves ("DDEAUTO", =cmd|'/c …'!A0)
     programs     programs hidden inside as embedded objects ("invoice.exe" packed into the document)
     links        the document's links → the Links tab ("Found in: invoice.docx")
     cut          a part was too big (or too many parts) to read safely — the rest wasn't checked
No XML parser is used (an attacker's XML can attack parsers — "billion laughs"): small, limited searches.
Only up to MAX_OFFICE_PARTS_TO_READ parts are read, each one safely (zip_reading.py).

Called by:  inspect_file.py
Uses:       zip_reading.py, file_type.py, ../email_parsing/limits.py
"""

import html
import re
from dataclasses import dataclass, field

from email_parsing.limits import MAX_LINKS_IN_FILE, MAX_OFFICE_PARTS_TO_READ
from file_risk.file_type import is_program, real_type
from file_risk.zip_reading import open_zip, read_inner

RELATIONSHIP = re.compile(rb"<Relationship\b[^>]{0,4000}>", re.IGNORECASE)
ATTRIBUTE = re.compile(rb"([A-Za-z]+)\s*=\s*\"([^\"]{0,4000})\"")
REMOTE_TYPES = (b"attachedtemplate", b"oleobject", b"frame", b"subdocument")
WORD_DDE = re.compile(rb"<w:instrText[^>]{0,200}>\s*DDE|w:instr=\"\s*DDE|DDEAUTO", re.IGNORECASE)
EXCEL_DDE = re.compile(rb"<f>[^<]{0,500}\w\|'[^<]{0,500}'![^<]{0,100}</f>|<ddeLink\b", re.IGNORECASE)
PACKED_PROGRAM = re.compile(rb"[\w\-. ]{1,100}\.(?:exe|scr|com|pif|js|jse|vbs|vbe|bat|cmd|ps1|hta|lnk|jar|msi|wsf)\x00",
                            re.IGNORECASE)
WEB_TARGET = (b"http://", b"https://", b"file:", b"\\\\")


@dataclass
class OfficeFacts:
    macros: bool = False
    remote: list = field(default_factory=list)
    auto_run: bool = False
    programs: list = field(default_factory=list)
    links: list = field(default_factory=list)
    cut: bool = False


def is_office(names: list[str]) -> bool:
    return "[Content_Types].xml" in names or ("mimetype" in names and "content.xml" in names)


def inspect_office(data: bytes, names: list[str]) -> OfficeFacts:
    facts = OfficeFacts()
    lower = [name.lower() for name in names]
    facts.macros = any(name.endswith("vbaproject.bin") or name.startswith(("xl/macrosheets/", "basic/"))
                       for name in lower)
    zip_file, _problem = open_zip(data)
    if zip_file is None:
        return facts

    wanted = [info for info in zip_file.infolist() if worth_reading(info.filename.lower())]
    facts.cut = len(wanted) > MAX_OFFICE_PARTS_TO_READ
    for info in wanted[:MAX_OFFICE_PARTS_TO_READ]:
        content = read_inner(zip_file, info)              # → zip_reading.py (safe against zip bombs)
        if content is None and info.file_size:
            facts.cut = True                              # too big / a zip bomb / locked: not read
        if not content:
            continue
        name = info.filename.lower()
        if name.endswith(".rels"):
            read_relationships(content, facts)
        elif "/embeddings/" in name:
            if is_program(real_type(content)) or PACKED_PROGRAM.search(content):
                facts.programs.append(info.filename)
        elif WORD_DDE.search(content) or EXCEL_DDE.search(content):
            facts.auto_run = True
    facts.links = facts.links[:MAX_LINKS_IN_FILE]
    return facts


def worth_reading(name: str) -> bool:
    return (name.endswith(".rels") or "/embeddings/" in name or name in ("word/document.xml", "content.xml")
            or name.startswith(("xl/worksheets/sheet", "xl/externallinks/")))


def read_relationships(content: bytes, facts: OfficeFacts):
    """<Relationship Type=".../hyperlink" Target="https://…" TargetMode="External"/>"""
    for tag in RELATIONSHIP.findall(content):
        attributes = {name.lower(): value for name, value in ATTRIBUTE.findall(tag)}
        if attributes.get(b"targetmode", b"").lower() != b"external":
            continue
        target = html.unescape(attributes.get(b"target", b"").decode("utf-8", "replace")).strip()
        kind = attributes.get(b"type", b"").lower()
        if any(kind.endswith(remote) for remote in REMOTE_TYPES) and target.encode().lower().startswith(WEB_TARGET):
            facts.remote.append(target)
        elif kind.endswith(b"hyperlink") and target:
            facts.links.append(target)
