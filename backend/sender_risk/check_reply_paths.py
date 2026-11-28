"""Check: where do REPLIES and BOUNCES go?  (Reply-To, Return-Path, Sender - compared to From)

The trick: From shows a real company, but "Reply" sends your answer to the attacker.
Owners are compared, never full names: mail.shop.example and shop.example are the same owner.
  strong  replyToFreeMail     From is a company, replies go to free mail
                              - From ceo@company.example, Reply-To ceo.company@gmail.com
  strong  replyToLookAlike    replies go to a LOOK-ALIKE of the From domain - company → cornpany
  medium  replyToOtherDomain  replies go to another domain (some newsletters do this innocently)
  weak    replyToService      replies go to a help desk service (Zendesk …) - normal
  weak    replyToPersonViaService  "Shira Golan via DocuSign" <dse@docusign.net>, replies go to Shira - normal:
                              a sending service (data/sending_services.txt) sends FOR a person, who gets the reply
  weak    bouncesTo           bounces go to another domain - very normal with sending services
  weak    senderOnBehalf      "Sender:" is another domain - mail programs show "on behalf of"

Called by:  score_sender.py
Uses:       ../risk_common/look_alike_letters.py, ../risk_common/letters_apart.py,
            ../risk_common/risk_levels.py, sender_lists.py, ../email_parsing/limits.py
"""

import re

from email_parsing.limits import MAX_SENDER_ADDRESSES
from risk_common.letters_apart import letters_apart
from risk_common.look_alike_letters import skeleton
from risk_common.risk_levels import finding
from sender_risk.sender_lists import is_free_mail, sending_service

VIA = re.compile(r"\svia\s", re.IGNORECASE)   # "Shira Golan via DocuSign"
SHORTEST_LOOK_ALIKE = 5   # letters - shorter names are too often 1-2 letters apart by chance
LONG_NAME = 9             # letters - from here, 2 letters apart still looks alike


def check_reply_paths(facts) -> list[dict]:
    sender = facts.sender
    if not sender or not sender.parts:
        return []
    found = []
    for reply in facts.addresses.reply_to[:MAX_SENDER_ADDRESSES]:
        found += reply_findings(reply, sender)

    bounce = facts.addresses.return_path
    if bounce and bounce.parts and bounce.parts.owner != sender.parts.owner:
        found.append(finding("bouncesTo", "weak", domain=sending_service(bounce.domain) or bounce.parts.owner))

    on_behalf = facts.addresses.sender
    if on_behalf and on_behalf.parts and on_behalf.parts.owner != sender.parts.owner:
        found.append(finding("senderOnBehalf", "weak", address=on_behalf.address))
    return found


def reply_findings(reply, sender) -> list[dict]:
    if not reply.parts:
        return [finding("replyToOtherDomain", "medium", address=reply.address)] if reply.address else []
    if reply.parts.owner == sender.parts.owner:
        return []
    if is_free_mail(reply) and not is_free_mail(sender):
        return [finding("replyToFreeMail", "strong", address=reply.address)]
    if looks_alike(reply.parts, sender.parts):
        return [finding("replyToLookAlike", "strong", address=reply.address, sender=sender.parts.owner)]
    service = sending_service(reply.domain)
    if service:
        return [finding("replyToService", "weak", service=service)]
    sent_by = sending_service(sender.domain)
    if sent_by and VIA.search(sender.name or ""):
        return [finding("replyToPersonViaService", "weak", address=reply.address, service=sent_by)]
    return [finding("replyToOtherDomain", "medium", address=reply.address)]


def looks_alike(reply_parts, sender_parts) -> bool:
    """cornpany ↔ company, c0mpany ↔ company, compnay ↔ company. The SAME name with another
    ending (company.example ↔ company.co) is only "another domain" - companies own several."""
    if reply_parts.name == sender_parts.name:
        return False
    reply_shape, sender_shape = skeleton(reply_parts.readable_name), skeleton(sender_parts.readable_name)
    if reply_shape == sender_shape:
        return True
    shortest = min(len(reply_shape), len(sender_shape))
    if shortest < SHORTEST_LOOK_ALIKE:
        return False
    return letters_apart(reply_shape, sender_shape) <= (2 if shortest >= LONG_NAME else 1)
