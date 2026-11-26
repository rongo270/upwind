"""Makes text safe to store in PostgreSQL.

Emails can hold characters PostgreSQL refuses to store: the "nothing" character (\\x00, NUL) and
half-broken letters (lone surrogates, from badly encoded emails). One of them would make the
whole save fail - so they become "�" first, the same mark a browser shows for a broken letter.

Called by:  email_history/save_email.py (sender, subject, file name and the whole result)
"""

import re

BROKEN_LETTER = "�"  # �
REFUSED_BY_POSTGRES = re.compile("[\x00\ud800-\udfff]")


def safe_text(text: str) -> str:
    return REFUSED_BY_POSTGRES.sub(BROKEN_LETTER, text)


def safe_json_value(value):
    """The same for every piece of text inside a result (dicts and lists, all the way down)."""
    if isinstance(value, str):
        return safe_text(value)
    if isinstance(value, dict):
        return {safe_text(str(key)): safe_json_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [safe_json_value(item) for item in value]
    return value
