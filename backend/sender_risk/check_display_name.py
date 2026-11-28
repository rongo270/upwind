"""Check: does the sender's NAME match the ADDRESS?  ("PayPal" <service@paypa1.com>)

The reader sees the name; the address is often hidden. Phishing puts a brand in the name.
  strong  brandNameWrongAddress       a brand's name, an address that isn't the brand's
  strong  companyNameFromFreeMail     a brand's name from free mail - "PayPal Support" <x@gmail.com>
                                      (even Google never sends official mail from @gmail.com)
  strong  yourCompanyNameFromOutside  your own company's name from outside - "Dana (Upwind)" <x@gmail.com>
  strong  nameHasOtherAddress         another address in the name - "support@paypal.com" <x@evil.example>
  strong  nameMixedAlphabets          one word mixes alphabets - "PаyPal" (Cyrillic а)
  medium  brandNameViaService         a brand's name from a sending service (Mailgun …) that doesn't mention it
  medium  teamNameFromFreeMail        a TEAM name from free mail - "IT Support" <x@gmail.com>
  medium  senderHiddenCharacters      invisible characters in the name
  weak    sentByServiceFor            sent through a service for the company - "Upwind" <x@upwind.comeet-notifications.com>

Which brand does a name name?  Look-alike letters are undone first, twice: once as usual and once
keeping capitals, so "PayPaI" (capital i) is PayPal. "Pay Pal", "PayPal-Support", "MyPayPal" count too.
False alarms: a brand word is often also a person's name or a word (Mizrahi, Chase, Ledger).
So a brand counts only when the REST of the name is company words (data/company_words.txt,
data/team_words.txt):  "Mizrahi Bank Support" → the bank;  "Dana Mizrahi" → a person.
The recipient's OWN company counts next to any name ("Dana Cohen | Upwind" is CEO fraud's favourite).
A brand's full sender NAME ("names" in brands.json - mostly Hebrew: "משטרת ישראל", "בנק לאומי") counts next to
any words too: it is long and specific, never a person's name ("משטרת ישראל - אגף התנועה").

Called by:  score_sender.py
Uses:       ../risk_common/look_alike_letters.py, ../risk_common/alphabets.py, ../risk_common/brand_match.py,
            ../risk_common/risk_levels.py, ../risk_common/hidden_characters.py, sender_lists.py,
            ../email_parsing/limits.py
"""

import re
import unicodedata

from email_parsing.limits import MAX_NAME_WORDS
from risk_common.alphabets import alphabets_in, is_allowed_mix, nice_list
from risk_common.brand_match import is_owned_by
from risk_common.look_alike_letters import skeleton
from risk_common.owner_domain import owner_parts
from risk_common.risk_levels import finding
from risk_common.hidden_characters import has_hidden_characters
from sender_risk.sender_lists import company_words, is_free_mail, sending_service, team_words

WORD = re.compile(r"\w+")
ADDRESS_IN_NAME = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
LONGEST_JOIN = 40     # letters - "P a y P a l" written with spaces is joined back, up to this long


def check_display_name(facts) -> list[dict]:
    sender = facts.sender
    if not sender or not sender.name:
        return []
    name = sender.name
    found = []
    if has_hidden_characters(name):
        found.append(finding("senderHiddenCharacters", "medium"))
    found += mixed_alphabet_words(name)

    other_address = address_in_name(name, sender)
    if other_address:
        return found + [finding("nameHasOtherAddress", "strong", written=other_address, address=sender.address)]

    brand = named_brand(name, facts.brands)
    if brand:
        return found + brand_findings(brand, sender)
    if is_free_mail(sender) and is_team_name(name):
        found.append(finding("teamNameFromFreeMail", "medium", name=name))
    return found


def brand_findings(brand: dict, sender) -> list[dict]:
    if is_free_mail(sender):
        code = "yourCompanyNameFromOutside" if brand.get("isRecipient") else "companyNameFromFreeMail"
        return [finding(code, "strong", brand=brand["name"], address=sender.address)]
    if sender.parts and is_owned_by(sender.parts, brand):
        return []
    service = sending_service(sender.domain)
    if service:
        mentioned = any(skeleton(word) in skeleton(sender.address) for word in brand["words"])
        if brand.get("isRecipient") or mentioned:
            return [finding("sentByServiceFor", "weak", brand=brand["name"], service=service)]
        return [finding("brandNameViaService", "medium", brand=brand["name"], service=service)]
    code = "yourCompanyNameFromOutside" if brand.get("isRecipient") else "brandNameWrongAddress"
    return [finding(code, "strong", brand=brand["name"], address=sender.address or "?")]


def named_brand(name: str, brands: list[dict]) -> dict | None:
    brand = brand_by_full_name(name, brands)
    if brand:
        return brand
    views = {tuple(words_of(skeleton(name))), tuple(words_of(skeleton(name, keep_case=True)))}
    allowed = company_words()
    for brand in brands:
        for brand_word in brand["words"]:
            target = skeleton(brand_word).replace("-", "").replace(".", "")
            for words in views:
                span = find_brand_word(words, target, allowed)
                if span is None:
                    continue
                rest = words[:span[0]] + words[span[1]:]
                if brand.get("isRecipient") or all(word in allowed or word.isdigit() for word in rest):
                    return brand
    return None


def brand_by_full_name(name: str, brands: list[dict]) -> dict | None:
    """A brand's full sender name, word for word, anywhere in the name ("משטרת ישראל - אגף התנועה")."""
    words = words_of(unicodedata.normalize("NFKC", name))
    for brand in brands:
        for full_name in brand.get("names", ()):
            target = words_of(full_name)
            if any(words[at:at + len(target)] == target for at in range(len(words) - len(target) + 1)):
                return brand
    return None


def find_brand_word(words: tuple, target: str, allowed: frozenset) -> tuple[int, int] | None:
    """Where the brand is in the name: one word ("paypal", "paypalsupport", "mypaypal"), or written
    across several words ("pay pal", "p a y p a l")."""
    for start, word in enumerate(words):
        at = word.find(target)
        if at >= 0:
            before, after = word[:at], word[at + len(target):]
            if (not before or before in allowed) and (not after or after in allowed):
                return start, start + 1
        joined = word
        for end in range(start + 1, len(words)):
            joined += words[end]
            if joined == target:
                return start, end + 1
            if len(joined) >= min(len(target), LONGEST_JOIN):
                break
    return None


def is_team_name(name: str) -> bool:
    words = words_of(name.casefold())
    team = team_words()
    return bool(words) and any(word in team for word in words) and all(word in company_words() for word in words)


def address_in_name(name: str, sender) -> str | None:
    """"support@paypal.com" <x@evil.example> - another address written as the name."""
    match = ADDRESS_IN_NAME.search(unicodedata.normalize("NFKC", name))   # NFKC: full-width ＠ → @
    if not match:
        return None
    written = owner_parts(match.group(1).lower().rstrip("."))
    if written and sender.parts and written.owner == sender.parts.owner:
        return None
    return match.group(0)


def mixed_alphabet_words(name: str) -> list[dict]:
    for word in words_of(name):
        alphabets = alphabets_in(word)
        if not is_allowed_mix(alphabets):
            return [finding("nameMixedAlphabets", "strong", word=word, alphabets=nice_list(alphabets))]
    return []


def words_of(text: str) -> list[str]:
    return [word.casefold() for word in WORD.findall(text)[:MAX_NAME_WORDS]]
