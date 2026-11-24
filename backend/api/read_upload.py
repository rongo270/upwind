"""Reads the uploaded email from the request, and stops as soon as it is too big.

The email is kept in memory only — it is never saved to disk.
"""

from fastapi import Request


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
