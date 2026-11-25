"""Lists the email's files (attachments): name, type, size.

Files are only described — never saved, opened or run.
An attached email (e.g. a suspicious email forwarded "as attachment") is listed as one file,
with its subject. What's inside it is not split yet.

Returns a list of
  {"name", "contentType", "size", "inline", "isEmail", "emailSubject"}
(../file_risk/score_files.py then adds each file's "risk".)

file_parts(message, warnings) → the parts that are files, in order — the SAME files, also for score_files.py
"""

from email_parsing.decode_header_value import decode_header_value
from email_parsing.is_file_part import is_file_part
from email_parsing.safe_filename import safe_filename
from email_parsing.walk_parts import walk_parts


def read_attachments(message, warnings) -> list[dict]:
    return [describe_file(part, number, warnings) for number, part in enumerate(file_parts(message, warnings), 1)]


def file_parts(message, warnings) -> list:
    return [part for part, _depth in walk_parts(message, warnings) if is_file_part(part)]


def describe_file(part, file_number, warnings) -> dict:
    content_type = part.get_content_type()
    disposition = part.get_content_disposition()
    is_email = part.get_content_maintype() == "message"

    inner_email = attached_email(part) if is_email else None
    if inner_email is not None:
        size = email_size(inner_email)
        subject = decode_header_value(inner_email.get("Subject", ""), warnings)
    else:
        size = len(part.get_payload(decode=True) or b"")
        subject = None

    return {
        "name": safe_filename(part, file_number),
        "contentType": content_type,
        "size": size,
        # "inline" = shown inside the message (e.g. a logo), not a separate download
        "inline": disposition == "inline" or (disposition is None and part.get("Content-ID") is not None),
        "isEmail": is_email,
        "emailSubject": subject,
    }


def attached_email(part):
    if not part.is_multipart():
        return None
    payload = part.get_payload()
    return payload[0] if payload else None


def email_size(inner_email) -> int:
    try:
        return len(inner_email.as_bytes())
    except Exception:
        return 0
