"""The sender checks' editable lists (data/) and small questions about an address.

  is_free_mail(address)       → True for gmail.com, outlook.com … (../risk_common/data/free_mail.txt)
  is_free_mail_owner(owner)   → the same for an owner domain ("gmail.com")
  sending_service(domain)     → "mailgun.org" for bounce.mailgun.org, or None (data/sending_services.txt)
  team_words() / company_words() / reply_prefixes()   the word lists in data/
(Invisible characters are in ../risk_common/hidden_characters.py - the wording check needs them too.)

Called by:  ../verdict/trust.py (is_free_mail_owner), check_authentication.py, check_display_name.py, check_sender_domain.py,
            check_reply_paths.py, check_fake_reply.py
Uses:       ../risk_common/risk_lists.py
"""

from functools import cache
from pathlib import Path

from risk_common.risk_lists import COMMON_DATA, ends_with_any, read_list

SENDER_DATA = Path(__file__).parent / "data"


def is_free_mail(address) -> bool:
    return bool(address and address.parts) and is_free_mail_owner(address.parts.owner)


def is_free_mail_owner(owner: str) -> bool:
    return owner in read_list(COMMON_DATA / "free_mail.txt")


def sending_service(domain: str) -> str | None:
    return ends_with_any(domain, read_list(SENDER_DATA / "sending_services.txt")) if domain else None


def team_words() -> frozenset[str]:
    return read_list(SENDER_DATA / "team_words.txt")


@cache
def company_words() -> frozenset[str]:
    return read_list(SENDER_DATA / "company_words.txt") | team_words()


def reply_prefixes() -> frozenset[str]:
    return read_list(SENDER_DATA / "reply_prefixes.txt")
