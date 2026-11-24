"""Goes over every part of an email, top to bottom, safely.

An email is a tree: parts can hold other parts. This walk:
- does not go inside an attached email (message/rfc822) — that whole email is one file
- stops after MAX_PARTS parts and skips parts nested deeper than MAX_DEPTH
- uses a list instead of recursion, so a deeply nested email can't crash it
"""

from email_parsing.limits import MAX_DEPTH, MAX_PARTS


def walk_parts(message, warnings):
    """Yields (part, depth) for each part. depth 0 is the email itself."""
    to_visit = [(message, 0)]
    visited = 0

    while to_visit:
        part, depth = to_visit.pop()
        visited += 1
        if visited > MAX_PARTS:
            warnings.add("tooManyParts")
            return
        yield part, depth

        if part.is_multipart() and part.get_content_maintype() != "message":
            if depth + 1 > MAX_DEPTH:
                warnings.add("tooDeep")
                continue
            children = part.get_payload()
            # reversed, so the first child is visited first
            to_visit.extend((child, depth + 1) for child in reversed(children))
