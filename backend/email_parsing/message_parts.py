"""Finds the parts of an email that make up the MESSAGE (not the files), in reading order.

An email often carries its message twice — a text version and an HTML version
("multipart/alternative"). Which one we take depends on who asks:
  prefer="text" → the text version  (the Content tab — read_body.py)
  prefer="html" → the HTML version, like a mail app shows it  (the reader view)
Text pieces around files ("Part one" [photo] "Part two") are all kept, in order.

find_message_parts(message, prefer, warnings) → [part, part, …]

Called by:  read_body.py (prefer="text"), ../reader_view/make_reader_view.py (prefer="html")
Uses:       is_file_part.py, decode_text.py (part_text — is a version empty?)
"""

from email_parsing.decode_text import part_text
from email_parsing.is_file_part import is_file_part
from email_parsing.limits import MAX_DEPTH, MAX_PARTS


def find_message_parts(message, prefer: str, warnings) -> list:
    found = []
    visited = [0]
    collect(message, 0, prefer, found, visited, warnings)
    return found


def collect(part, depth, prefer, found, visited, warnings):
    visited[0] += 1
    if visited[0] > MAX_PARTS:
        warnings.add("tooManyParts")
        return
    if depth > MAX_DEPTH:
        warnings.add("tooDeep")
        return
    if is_file_part(part):
        return

    if not part.is_multipart():
        # text/plain or text/html — or a broken multipart whose parts couldn't be found (read as text)
        found.append(part)
        return

    children = [child for child in part.get_payload() if not is_file_part(child)]
    if part.get_content_type() == "multipart/alternative":
        best = pick_version(children, prefer, warnings)
        if best is not None:
            collect(best, depth + 1, prefer, found, visited, warnings)
    else:
        for child in children:
            collect(child, depth + 1, prefer, found, visited, warnings)


def pick_version(children, prefer, warnings):
    """multipart/alternative = the same message in several versions. Take just one."""
    def first(content_type, must_have_text=True):
        for child in children:
            if child.get_content_type() == content_type:
                if not must_have_text or part_text(child, warnings).strip():
                    return child
        return None

    containers = [child for child in children if child.is_multipart()]  # e.g. HTML + its pictures
    container = containers[0] if containers else None

    if prefer == "html":
        choices = (first("text/html"), container, first("text/plain"))
    else:
        choices = (first("text/plain"), first("text/html"), container)
    for choice in choices:
        if choice is not None:
            return choice
    # Only empty versions: take any of them.
    return first("text/html", must_have_text=False) or first("text/plain", must_have_text=False)
