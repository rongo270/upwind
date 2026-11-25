"""Check: a link that IMITATES a well-known brand (data/brands.json) or the recipient's own company.

A link to a domain the brand really owns is never flagged (login.paypal.com is PayPal's).
For any other owner, in this order:
  strong  brandWrongEnding       the brand's exact name, another ending          paypal.co
  strong  brandLookAlike          the same after undoing look-alike letters       paypa1, pаypal, rnicrosoft
  strong  brandTypo               1 letter off a long brand (6+ letters)          paypall, paypla
  strong  brandWithSecurityWord   the brand + a phishing word in the name         paypal-verify.com
  medium  brandNearTypo           2 letters off a very long brand (9+ letters)
  medium  brandInName             the brand in the name or subdomain, nothing else  paypal-fees-guide.com
  medium  brandInPath             the brand only in the path                      evil.com/paypal/login
For the recipient's company (recipient_company.py) the look-alike codes become "yourCompanyLookAlike".

Worst cases handled:
  - short brands (5 letters or less) only count as a whole word, or with a known add-on
    (apple, appleid, apple-support — but not pineapple; ups but not groups / upstairs)
  - "1–2 letters off" is only for long brands, so apply.com is not "apple"
  - hyphens and dots inside the name are ignored too: pay-pal.com, p.aypal.com

Called by:  score_links.py
Uses:       owner_domain.py, look_alike_letters.py, letters_apart.py, risk_lists.py
"""

import re
from urllib.parse import unquote, urlsplit

from link_risk.letters_apart import letters_apart
from link_risk.look_alike_letters import skeleton
from link_risk.owner_domain import owner_parts
from link_risk.risk_levels import finding
from link_risk.risk_lists import read_list

SHORT_BRAND = 5        # letters — shorter brands need a whole-word match
TYPO_BRAND = 6         # letters — from here, 1 letter off counts
LONG_TYPO_BRAND = 9    # letters — from here, 2 letters off counts (as medium)
SHORT_ADD_ONS = {"id", "support", "secure", "login", "signin", "account", "accounts", "bank", "online",
                 "pay", "mail", "help", "service", "verify", "update", "app", "store", "web", "portal"}
COUNTRY_ENDING = re.compile(r"^(?:[a-z]{2}|(?:co|com|net|org|gov|ac|edu|ne|or)\.[a-z]{2})$")


def check_brand_lookalike(link: dict, context) -> list[dict]:
    parts = owner_parts(link.get("hostAscii"))
    if not parts:
        return []
    found = []
    for brand in context.brands:
        if is_owned_by(parts, brand):
            continue
        found += findings_for_brand(brand, parts, link)
    strong = [item for item in found if item["strength"] == "strong"]
    return strong[:2] if strong else found[:2]


def is_owned_by(parts, brand: dict) -> bool:
    if parts.owner in brand["domains"]:
        return True
    words = brand["words"]
    return bool(brand.get("countryEndings")) and parts.name in words and COUNTRY_ENDING.match(parts.ending) is not None


def findings_for_brand(brand: dict, parts, link: dict) -> list[dict]:
    is_company = brand.get("isRecipient", False)
    look_alike_code = "yourCompanyLookAlike" if is_company else None
    name = parts.readable_name
    whole = name.replace("-", "").replace(".", "")
    tokens = [token for token in re.split(r"[-.]", name) if token]

    for word in brand["words"]:
        word_skeleton = skeleton(word)

        if name == word:
            return [finding(look_alike_code or "brandWrongEnding", "strong", brand=brand["name"], owner=parts.owner)]
        if whole == word:   # pay-pal, p.aypal — the brand with hyphens or dots put in
            return [finding(look_alike_code or "brandLookAlike", "strong", brand=brand["name"], name=name)]

        for candidate in dict.fromkeys([whole, *tokens]):
            if candidate != word and skeleton(candidate) == word_skeleton:
                return [finding(look_alike_code or "brandLookAlike", "strong", brand=brand["name"], name=candidate)]

        if len(word) >= TYPO_BRAND:
            for candidate in dict.fromkeys([whole, *tokens]):
                apart = letters_apart(skeleton(candidate), word_skeleton)
                if apart == 1:
                    return [finding(look_alike_code or "brandTypo", "strong", brand=brand["name"], name=candidate)]
                if apart == 2 and len(word) >= LONG_TYPO_BRAND:
                    return [finding("brandNearTypo", "medium", brand=brand["name"], name=candidate)]

        if contains_brand(word, whole, tokens):
            security_word = first_security_word(whole)
            if security_word:
                return [finding("brandWithSecurityWord", "strong", brand=brand["name"], word=security_word, owner=parts.owner)]
            return [finding("brandInName", "medium", brand=brand["name"], owner=parts.owner)]

        sub = ".".join(parts.subdomains).lower()
        if sub and contains_brand(word, sub.replace("-", "").replace(".", ""), re.split(r"[-.]", sub)):
            return [finding("brandInName", "medium", brand=brand["name"], owner=parts.owner)]

        path = unquote(urlsplit(link["realUrl"]).path).lower() if link["scheme"] in ("http", "https") else ""
        path_tokens = [token for token in re.split(r"[^a-z0-9]+", path) if token]
        if path and contains_brand(word, path.replace("-", ""), path_tokens):
            return [finding("brandInPath", "medium", brand=brand["name"])]
    return []


def contains_brand(word: str, whole: str, tokens: list[str]) -> bool:
    if len(word) > SHORT_BRAND:
        return word in whole
    for token in tokens:
        if token == word:
            return True
        if token.startswith(word) and token[len(word):] in SHORT_ADD_ONS:
            return True
        if token.endswith(word) and token[: -len(word)] in SHORT_ADD_ONS:
            return True
    return False


def first_security_word(whole: str) -> str | None:
    for word in sorted(read_list("security_words.txt"), key=len, reverse=True):
        if word in whole:
            return word
    return None
