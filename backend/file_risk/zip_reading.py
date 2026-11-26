"""Reading a ZIP file SAFELY, in memory - shared by archive_file.py and office_file.py
(Word / Excel / PowerPoint files are ZIP files too).

Worst cases handled:
  - 10,000+ files inside: the count is read from the ZIP's last bytes FIRST; too many → not opened at all
  - zip bombs: an inner file is unpacked only if it is small (MAX_INNER_FILE_BYTES) and doesn't grow
    more than MAX_UNPACK_RATIO times - never trusting the size it claims: reading stops at the limit
  - password-protected or broken inner files: skipped, never a crash

  open_zip(data)                  → (zipfile.ZipFile | None, problem)   problem = "tooManyFiles" | "broken" | None
  read_inner(zip_file, info)      → the inner file's bytes, or None when it is not safe to unpack
  is_locked(info)                 → is this inner file password-protected?

Called by:  archive_file.py, office_file.py
Uses:       Python's built-in zipfile, ../email_parsing/limits.py
"""

import io
import struct
import zipfile

from email_parsing.limits import MAX_INNER_FILE_BYTES, MAX_UNPACK_RATIO, MAX_ZIP_ENTRIES

END_RECORD = b"PK\x05\x06"
END_RECORD_SEARCH = 65_557            # the end record + the longest comment a ZIP can have
ZIP64_COUNT = 0xFFFF                  # "the real count is in a ZIP64 record" - far more than we read anyway


def open_zip(data: bytes):
    count = entry_count(data)
    if count is None:
        return None, "broken"
    if count > MAX_ZIP_ENTRIES:
        return None, "tooManyFiles"
    try:
        return zipfile.ZipFile(io.BytesIO(data)), None
    except Exception:
        return None, "broken"


def entry_count(data: bytes) -> int | None:
    """How many files the ZIP says it holds - read without opening it."""
    at = data.rfind(END_RECORD, max(0, len(data) - END_RECORD_SEARCH))
    if at < 0 or len(data) < at + 12:
        return None
    count = struct.unpack_from("<H", data, at + 10)[0]
    return MAX_ZIP_ENTRIES + 1 if count == ZIP64_COUNT else count


def read_inner(zip_file, info) -> bytes | None:
    if is_locked(info) or info.file_size > MAX_INNER_FILE_BYTES:
        return None
    if info.compress_size and info.file_size / info.compress_size > MAX_UNPACK_RATIO and info.file_size > 1024 * 1024:
        return None
    try:
        with zip_file.open(info) as inner:
            return inner.read(MAX_INNER_FILE_BYTES)        # never more, whatever the size it claims
    except Exception:
        return None


def is_locked(info) -> bool:
    return bool(info.flag_bits & 0x1)
