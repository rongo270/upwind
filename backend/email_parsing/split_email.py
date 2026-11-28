"""The main entry: splits one raw email into headers, content, files, links and a reader view.

    split_email(raw_bytes) → {"headers", "sender", "content", "wording", "files", "links", "readerView",
                              "warnings", "verdict"}   (every link and every file has its "risk")

Uses Python's built-in "email" library to read the email, then:
  read_headers.py                      → headers
  ../sender_risk/score_sender.py       → sender (is the sender who they say they are? low / medium / high + reasons)
  read_body.py                         → content (the message text)
  ../content_risk/score_content.py     → wording (does the text sound like phishing? + where to mark it)
  read_attachments.py                  → files
  ../file_risk/score_files.py          → each file's risk (name, real type, what's inside)
  ../link_finding/find_links.py        → links (from every place a link can hide)
  ../link_risk/score_links.py          → each link's risk (low / medium / high + reasons)
  ../reader_view/make_reader_view.py   → readerView (a safe copy, shown like a mail app)
  ../content_risk/check_picture_message.py  → a picture-only message that links elsewhere: one more wording sign
  ../verdict/score_email.py            → verdict: ONE grade for the whole email (score 0-100 + level) - last
Problems that don't stop the reading become "warnings" (parse_warnings.py).

Called by:  api/parse_route.py - for every email sent to POST /api/parse
"""

from email.parser import BytesParser
from email.policy import Compat32

from content_risk.check_picture_message import add_picture_sign
from content_risk.score_content import score_content
from email_parsing.decode_text import decode_bytes
from email_parsing.parse_warnings import ParseWarnings
from email_parsing.read_attachments import read_attachments
from email_parsing.read_body import make_content, read_body
from email_parsing.read_headers import empty_headers, read_headers
from file_risk.inspect_file import InspectedFiles
from file_risk.score_files import score_files
from email_parsing.walk_parts import walk_parts
from link_finding.find_links import find_links, find_links_in_pasted_text
from link_risk.score_links import score_links
from reader_view.make_reader_view import make_reader_view, make_text_reader_view
from sender_risk.score_sender import score_sender
from verdict.score_email import score_email

# If none of these is present, the text isn't a full email (e.g. only the body was pasted).
KNOWN_EMAIL_HEADERS = {
    "from", "to", "subject", "date", "received", "message-id", "mime-version",
    "content-type", "return-path", "delivered-to", "reply-to", "cc", "sender",
}


class EmailTooComplexError(Exception):
    """The email is nested so deeply that it can't be read safely."""


class KeepRawHeaders(Compat32):
    """Python's older, simpler reading mode ("compat32"): it never fails on badly written headers.

    One change: normally it turns header bytes that aren't plain English into "???".
    This keeps them, so decode_header_value.py can decode them properly (e.g. Hebrew file names).
    """

    def header_fetch_parse(self, name, value):
        return value


READING_MODE = KeepRawHeaders()


def split_email(raw_email: bytes) -> dict:
    warnings = ParseWarnings()
    raw_email = remove_junk_at_start(raw_email)

    try:
        message = BytesParser(policy=READING_MODE).parsebytes(raw_email)

        if not has_email_headers(message):
            warnings.add("noHeaders")
            text = decode_bytes(raw_email, None)
            links = find_links_in_pasted_text(text, warnings)
            score_links(links, [])
            content = make_content(text, "text")
            result = {
                "headers": empty_headers(),
                "sender": None,   # pasted text has no sender to check
                "content": content,
                "wording": score_content(None, [], content),
                "files": [],
                "links": links,
                "readerView": make_text_reader_view(text, links),
                "warnings": warnings.as_list(),
            }
            result["verdict"] = score_email(result)                    # → ../verdict/score_email.py
            return result

        headers = read_headers(message, warnings)                       # → read_headers.py
        sender = score_sender(message, headers["all"])                 # → ../sender_risk/score_sender.py
        inspected = InspectedFiles()                                   # each attachment is read once (../file_risk/)
        links = find_links(message, headers["all"], warnings, inspected)  # → ../link_finding/find_links.py
        score_links(links, headers["all"])                             # → ../link_risk/score_links.py
        content = read_body(message, warnings)                         # → read_body.py
        files = read_attachments(message, warnings)                    # → read_attachments.py
        score_files(message, files, inspected)                         # → ../file_risk/score_files.py
        result = {
            "headers": headers,
            "sender": sender,
            "content": content,
            "wording": score_content(message, headers["all"], content), # → ../content_risk/score_content.py
            "files": files,
            "links": links,
            "readerView": make_reader_view(message, links, warnings),  # → ../reader_view/make_reader_view.py
        }
        add_picture_sign(result, message)                              # → ../content_risk/check_picture_message.py
        note_structure_problems(message, warnings)
    except RecursionError as error:
        raise EmailTooComplexError from error

    result["warnings"] = warnings.as_list()
    result["verdict"] = score_email(result)                             # → ../verdict/score_email.py
    return result


def remove_junk_at_start(raw_email: bytes) -> bytes:
    """A UTF-8 "BOM" mark or empty lines at the very top would hide all the headers."""
    raw_email = raw_email.removeprefix(b"\xef\xbb\xbf")
    return raw_email.lstrip(b" \t\r\n")


def has_email_headers(message) -> bool:
    return any(name.lower() in KNOWN_EMAIL_HEADERS for name in message.keys())


def note_structure_problems(message, warnings):
    """Python notes the broken spots it worked around (missing dividers, bad base64, …)."""
    for part, _depth in walk_parts(message, warnings):
        for defect in part.defects:
            warnings.add("brokenStructure", type(defect).__name__)
