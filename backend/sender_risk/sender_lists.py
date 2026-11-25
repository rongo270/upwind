"""The sender checks' editable lists (data/) and small questions about an address.

  is_free_mail(address)       → True for gmail.com, outlook.com … (../risk_common/data/free_mail.txt)
  sending_service(domain)     → "mailgun.org" for bounce.mailgun.org, or None (data/sending_services.txt)
  team_words() / company_words() / reply_prefixes()   the word lists in data/
  has_hidden_characters(text) → invisible characters that hide a word from filters ("Pay<zero-width space>Pal")

Hidden characters: only the ones used as TRICKS. Zero-width joiners (emoji 👨‍👩‍👧, Persian),
and the left/right marks and isolates that Hebrew and Arabic text uses, are allowed.
Direction flips are already shown as visible markers "[U+202E]" by decode_header_value.py.

Called by:  check_authentication.py, check_display_name.py, check_sender_domain.py,
            check_reply_paths.py, check_fake_reply.py
Uses:       ../risk_common/risk_lists.py
"""

import re
from functools import cache
from pathlib import Path

from risk_common.risk_lists import COMMON_DATA, ends_with_any, read_list

SENDER_DATA = Path(__file__).parent / "data"
HIDDEN_TRICKS = re.compile(r"[\u00ad\u180e\u200b\u2060-\u2064\ufeff\u202d\u202e]|\[U\+202[DE]\]")


def is_free_mail(address) -> bool:
    return bool(address and address.parts) and address.parts.owner in read_list(COMMON_DATA / "free_mail.txt")


def sending_service(domain: str) -> str | None:
    return ends_with_any(domain, read_list(SENDER_DATA / "sending_services.txt")) if domain else None


def team_words() -> frozenset[str]:
    return read_list(SENDER_DATA / "team_words.txt")


@cache
def company_words() -> frozenset[str]:
    return read_list(SENDER_DATA / "company_words.txt") | team_words()


def reply_prefixes() -> frozenset[str]:
    return read_list(SENDER_DATA / "reply_prefixes.txt")


def has_hidden_characters(text: str) -> bool:
    return bool(text) and HIDDEN_TRICKS.search(text) is not None
