"""Reads the uploaded email from the request, and stops as soon as it is too big.
Also reads the file's name, which the page sends in the X-File-Name header (for the History list).

The email is kept in memory only - it is never saved to disk.

Called by:  api/parse_route.py
Uses:       email_parsing/limits.py (MAX_SAVED_TEXT_CHARS)
"""

from urllib.parse import unquote

from fastapi import Request

from email_parsing.limits import MAX_SAVED_TEXT_CHARS


class EmailTooBigError(Exception):
    pass


async def read_request_bytes(request: Request, limit: int) -> bytes:
    # Quick check: the browser usually says the size up front.
    declared_size = request.headers.get("content-length", "")
    if declared_size.isdigit() and int(declared_size) > limit:
        raise EmailTooBigError

    # Real check while reading, in case the declared size was missing or wrong.
    chunks = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > limit:
            raise EmailTooBigError
        chunks.append(chunk)
    return b"".join(chunks)


def uploaded_file_name(request: Request) -> str | None:
    """invoice.eml - or None when the email was pasted. The page sends the name %-encoded
    (headers can only carry plain English letters); any folder part is removed."""
    name = unquote(request.headers.get("x-file-name", "")).replace("\\", "/").rsplit("/", 1)[-1].strip()
    return name[:MAX_SAVED_TEXT_CHARS] or None
