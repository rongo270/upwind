"""Check: the SUBJECT line's tricks.

  medium  fakeReply                 "RE: Invoice" - but the email isn't a reply to anything ({prefix}: "RE:", "AW:" …)
  medium  subjectHiddenCharacters   invisible characters hide words from filters ("Pass<zero-width space>word")

How we know it's not a real reply: a real reply carries the earlier email's ID in "In-Reply-To" or
"References" (Outlook also adds "Thread-Index"). A fake "RE:" makes you believe you started the
conversation. Reply words in many languages are in data/reply_prefixes.txt ("RE", "AW", "השב" …).
"FW:" is not judged - forwarding often starts a new conversation innocently.

Called by:  score_sender.py
Uses:       ../risk_common/risk_levels.py, ../risk_common/hidden_characters.py, sender_lists.py
"""

import re

from risk_common.risk_levels import finding
from risk_common.hidden_characters import has_hidden_characters
from sender_risk.sender_lists import reply_prefixes

THREAD_HEADERS = ("in-reply-to", "references", "thread-index")
PREFIX = re.compile(r"^\s*([^\s:：\[]+)\s*(?:\[\d+\])?\s*[:：]")


def check_fake_reply(facts) -> list[dict]:
    found = []
    if has_hidden_characters(facts.subject):
        found.append(finding("subjectHiddenCharacters", "medium"))
    prefix = reply_prefix(facts.subject)
    if prefix and not any(facts.has_header(name) for name in THREAD_HEADERS):
        found.append(finding("fakeReply", "medium", prefix=prefix))
    return found


def reply_prefix(subject: str) -> str | None:
    """The reply word the subject starts with, as written ("RE:", "AW:", "השב:"), or None."""
    match = PREFIX.match(subject or "")
    if match and match.group(1).casefold() in reply_prefixes():
        return match.group(0).strip()
    return None
