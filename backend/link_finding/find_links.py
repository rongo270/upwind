"""THE MAIN FILE for links: goes over every place in an email where a link can hide.

  find_links(message, all_headers, warnings, inspected) → list of links (see link_list.py)
      inspected = ../file_risk/inspect_file.py's InspectedFiles: the links inside PDF / Office files

Called by:  email_parsing/split_email.py  (split_email → find_links, or find_links_in_pasted_text)
Uses:       link_list.py           - LinkList: one list per email; every link found goes in with .add()
            find_links_in_text.py  - links in plain text (text parts, .txt/.ics attachments, pasted text)
            find_links_in_html.py  - links in HTML (HTML parts, .html/.svg attachments)
            email_parsing/…        - walk_parts, is_file_part, part_text, read_headers, safe_filename, …
            ../file_risk/inspect_file.py - the links inside PDF / Office files (each file is read once)

Places searched:
- headers:  List-Unsubscribe & co, and any header that contains "://"
- the message: EVERY text and HTML version (an attacker can put different links in each)
- attachments: HTML / SVG pages, text files (.txt, .ics, .url, .rtf …), attached emails
  (searched like a full email, up to MAX_ATTACHED_EMAIL_DEPTH levels), and the links INSIDE
  PDF / Word / Excel / PowerPoint files (read by ../file_risk/ - found in: "fileLink")
Not yet: QR codes in pictures (a later step).
"""

import re

from email_parsing.decode_text import decode_bytes, part_text
from email_parsing.is_file_part import is_file_part
from email_parsing.limits import MAX_ATTACHED_EMAIL_DEPTH
from email_parsing.read_attachments import attached_email
from email_parsing.read_headers import read_headers
from email_parsing.safe_filename import safe_filename
from email_parsing.walk_parts import walk_parts
from link_finding.find_links_in_html import find_links_in_html
from link_finding.find_links_in_text import SCHEME_LINK, find_links_in_text
from link_finding.link_list import LinkList

LIST_HEADERS = {"list-unsubscribe", "list-subscribe", "list-help", "list-post", "list-archive", "list-owner"}
IN_ANGLE_BRACKETS = re.compile(r"<([^<>]+)>")

HTML_FILE_TYPES = {"text/html", "application/xhtml+xml", "image/svg+xml"}
HTML_FILE_ENDINGS = (".html", ".htm", ".xhtml", ".shtml", ".svg", ".svgz")
TEXT_FILE_ENDINGS = (".txt", ".csv", ".ics", ".vcf", ".url", ".json", ".xml", ".md", ".log", ".rtf")   # .rtf: its links are plain text


def find_links(message, all_headers, warnings, inspected=None) -> list[dict]:
    links = LinkList(warnings)                                # → link_list.py: the one list for this email
    add_header_links(links, all_headers, in_file=None)        # 1. headers
    add_message_links(links, message, in_file=None, depth=0, inspected=inspected)  # 2. message parts  3. attachments
    return links.as_list()                                    # → back to split_email.py


def find_links_in_pasted_text(text: str, warnings) -> list[dict]:
    """For text pasted without headers - the whole text is the message."""
    links = LinkList(warnings)
    add_text_links(links, text, in_file=None)
    return links.as_list()


def add_header_links(links, all_headers, in_file):
    for header in all_headers:
        name, value = header["name"], header["value"]
        if name.lower() in LIST_HEADERS:
            for inside in IN_ANGLE_BRACKETS.findall(value):
                links.add(inside, "header", in_file, detail=name)
        elif "://" in value:
            for match in SCHEME_LINK.finditer(value):
                links.add(match.group(), "header", in_file, detail=name)


def add_message_links(links, message, in_file, depth, inspected=None):
    file_number = 0
    for part, _depth in walk_parts(message, links.warnings):
        if is_file_part(part):
            file_number += 1
            add_attachment_links(links, part, in_file, depth, file_number, inspected)
        elif not part.is_multipart():
            text = part_text(part, links.warnings)
            if part.get_content_type() == "text/html":
                add_html_links(links, text, in_file)
            else:
                add_text_links(links, text, in_file)


def add_attachment_links(links, part, in_file, depth, file_number, inspected=None):
    name = safe_filename(part, file_number)
    place = name if in_file is None else f"{in_file} › {name}"
    content_type = part.get_content_type()

    if part.get_content_maintype() == "message":
        inner = attached_email(part)
        if inner is not None and depth < MAX_ATTACHED_EMAIL_DEPTH:
            add_header_links(links, read_headers(inner, links.warnings)["all"], place)
            add_message_links(links, inner, place, depth + 1, inspected)
        return

    lower_name = name.lower()
    if content_type in HTML_FILE_TYPES or lower_name.endswith(HTML_FILE_ENDINGS):
        add_html_links(links, attachment_text(part, links), place)
    elif part.get_content_maintype() == "text" or lower_name.endswith(TEXT_FILE_ENDINGS):
        add_text_links(links, attachment_text(part, links), place)
    elif inspected is not None:
        for link in inspected.get(part, name).links:      # → ../file_risk/inspect_file.py (PDF / Word / Excel)
            links.add(link, "fileLink", place)            # → link_list.py


def attachment_text(part, links) -> str:
    return decode_bytes(part.get_payload(decode=True) or b"", part.get_content_charset(), links.warnings)


def add_html_links(links, html, in_file):
    for link, where, link_text, notes in find_links_in_html(html, links.budget):  # → find_links_in_html.py
        links.add(link, where, in_file, link_text=link_text, notes=notes)          # → link_list.py


def add_text_links(links, text, in_file):
    for link, notes in find_links_in_text(text, links.budget):  # → find_links_in_text.py
        links.add(link, "text", in_file, notes=notes)            # → link_list.py
