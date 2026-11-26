"""Gets an attachment's file name, decoded and made safe to show.

- decodes names like  filename*=utf-8''%D7%93%D7%95%D7%97.pdf  and  "=?UTF-8?B?...?="
- keeps only the last part of a path:  "../../etc/passwd" → "passwd",  "C:\\x\\evil.exe" → "evil.exe"
- gives a name to files without one:  "attachment-3.pdf"
(The file is never saved anywhere - the name is only shown.)
"""

import mimetypes
import re

from email_parsing.decode_header_value import decode_header_value

MAX_NAME_CHARS = 200


def raw_filename(part) -> str | None:
    try:
        return part.get_filename()
    except Exception:  # a badly written Content-Disposition / Content-Type header
        return None


def safe_filename(part, file_number: int) -> str:
    name = decode_header_value(raw_filename(part) or "")
    name = re.split(r"[/\\]", name)[-1].strip()   # last part of any path

    if name in ("", ".", ".."):
        extension = mimetypes.guess_extension(part.get_content_type()) or ".bin"
        return f"attachment-{file_number}{extension}"

    if len(name) > MAX_NAME_CHARS:
        # Cut the middle, keep the end - the extension (".exe") matters most.
        name = name[:150] + "…" + name[-40:]
    return name
