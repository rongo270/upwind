"""Decides if a part of the email is a file (attachment) or part of the message text.

A part is a FILE when it is:
- an attached email (message/...)
- marked "attachment", or has a file name
- anything that isn't plain text or HTML (images, PDFs, calendar invites, …)
Everything else (text/plain or text/html without a file name) is the message text.
"""

from email_parsing.safe_filename import raw_filename

MESSAGE_TEXT_TYPES = ("text/plain", "text/html")


def is_file_part(part) -> bool:
    if part.get_content_maintype() == "message":
        return True
    if part.get_content_maintype() == "multipart":
        # A container of other parts — or a broken one whose parts couldn't be found,
        # which is then read as text.
        return False
    if (part.get_content_disposition() or "") == "attachment":
        return True
    if raw_filename(part):
        return True
    return part.get_content_type() not in MESSAGE_TEXT_TYPES
