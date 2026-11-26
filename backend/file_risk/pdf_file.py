"""What a PDF can DO - found the way the well-known "pdfid" tool does it: by searching its commands.
No PDF reader is used (a broken or booby-trapped PDF can make readers hang), and nothing is run.

  inspect_pdf(data) → PdfFacts
     javascript    /JavaScript or /JS - code that runs inside the PDF reader
     launch        /Launch - starts a program or opens a file
     files         /EmbeddedFile - files hidden inside the PDF, with their names (/F (invoice.exe))
     submits_form  /SubmitForm - sends what you type into the PDF to a server
     locked        /Encrypt - parts are locked, so they couldn't be checked
     links         /URI (https://…) - the PDF's links → the Links tab ("Found in: invoice.pdf")
     cut           a limit was reached, so the rest wasn't checked (an attacker could hide things there)
Tricks handled:
  - compressed parts: every "stream … endstream" is unpacked (zlib), within MAX_PDF_STREAMS and
    MAX_PDF_UNPACKED_BYTES - a "PDF bomb" can't fill the memory
  - disguised command names: /J#61vaScript is /JavaScript (#61 = "a")
  - escapes in links: (https:\\/\\/…), octal \\150, <68747470…> (hex), UTF-16 text
Known limits: text written ON the page (not a real link) isn't read; rarer packings (LZW, ASCII85)
aren't unpacked; the page's pictures (QR codes) are a later step.

Called by:  inspect_file.py
Uses:       ../email_parsing/limits.py
"""

import re
import zlib
from dataclasses import dataclass, field

from email_parsing.limits import MAX_LINKS_IN_FILE, MAX_PDF_STREAMS, MAX_PDF_UNPACKED_BYTES

STREAM_START = re.compile(rb"stream\r?\n")
STREAM_END = b"endstream"
NAME_ESCAPE = re.compile(rb"#([0-9A-Fa-f]{2})")
COMMAND = re.compile(rb"/(JavaScript|JS|Launch|EmbeddedFile|SubmitForm|Encrypt)(?![A-Za-z0-9])")
LITERAL_URI = re.compile(rb"/URI\s*\(((?:\\.|[^\\)]){1,2000})\)", re.DOTALL)
HEX_URI = re.compile(rb"/URI\s*<([0-9A-Fa-f\s]{2,4000})>")
FILE_NAME = re.compile(rb"/(?:UF|F)\s*\(((?:\\.|[^\\)]){1,300})\)", re.DOTALL)
ESCAPES = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f"}
LITERAL_ESCAPE = re.compile(rb"\\([0-7]{1,3}|\r?\n|.)", re.DOTALL)


@dataclass
class PdfFacts:
    javascript: bool = False
    launch: bool = False
    files: list = field(default_factory=list)
    submits_form: bool = False
    locked: bool = False
    links: list = field(default_factory=list)
    cut: bool = False


def inspect_pdf(data: bytes) -> PdfFacts:
    facts = PdfFacts()
    for part in pdf_parts(data, facts):
        commands = {match.group(1) for match in COMMAND.finditer(NAME_ESCAPE.sub(unescape_name, part))}
        facts.javascript |= bool(commands & {b"JavaScript", b"JS"})
        facts.launch |= b"Launch" in commands
        facts.submits_form |= b"SubmitForm" in commands
        facts.locked |= b"Encrypt" in commands
        if b"EmbeddedFile" in commands:
            facts.files += [pdf_text(read_literal(m.group(1))) for m in FILE_NAME.finditer(part)] or ["?"]
        facts.links += [pdf_text(read_literal(m.group(1))) for m in LITERAL_URI.finditer(part)]
        facts.links += [pdf_text(read_hex(m.group(1))) for m in HEX_URI.finditer(part)]
    facts.links = [link.strip() for link in dict.fromkeys(facts.links) if link.strip()][:MAX_LINKS_IN_FILE]
    facts.files = list(dict.fromkeys(facts.files))
    return facts


def pdf_parts(data: bytes, facts: PdfFacts):
    """The file itself, then each compressed part, unpacked - within the limits (facts.cut when one is reached)."""
    yield data
    unpacked_total, position = 0, 0
    for count in range(MAX_PDF_STREAMS + 1):
        start = STREAM_START.search(data, position)
        if not start:
            return
        end = data.find(STREAM_END, start.end())
        if end < 0:
            return
        position = end + len(STREAM_END)
        room = MAX_PDF_UNPACKED_BYTES - unpacked_total
        if room <= 0 or count >= MAX_PDF_STREAMS:
            facts.cut = True
            return
        unpacked = unpack(data[start.end():end], room)
        if unpacked:
            unpacked_total += len(unpacked)
            facts.cut |= len(unpacked) >= room
            yield unpacked


def unpack(raw: bytes, room: int) -> bytes | None:
    try:
        return zlib.decompressobj().decompress(raw.strip(b"\r\n"), room)   # never more than "room" bytes
    except zlib.error:
        return None             # not compressed with zlib (or broken) - the raw bytes were already searched


def unescape_name(match) -> bytes:
    return bytes([int(match.group(1), 16)])


def read_literal(raw: bytes) -> bytes:
    """A PDF (string): \\( \\) \\\\ \\n and \\101-style octal escapes."""
    def replace(match):
        escape = match.group(1)
        if escape[:1].isdigit():
            return bytes([int(escape, 8) & 0xFF])
        if escape in (b"\n", b"\r\n"):
            return b""
        return ESCAPES.get(escape, escape)
    return LITERAL_ESCAPE.sub(replace, raw)


def read_hex(raw: bytes) -> bytes:
    digits = re.sub(rb"\s", b"", raw)
    try:
        return bytes.fromhex((digits + b"0" if len(digits) % 2 else digits).decode())
    except ValueError:
        return b""


def pdf_text(raw: bytes) -> str:
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be", "replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")
