"""Does a WEB ADDRESS imitate a brand (data/brands.json) or the recipient's own company?
Shared by the link checks and the sender checks, so links and senders follow exactly the same rules.

A domain the brand really owns is never flagged (login.paypal.com is PayPal's) - and a domain ANY brand really
owns never imitates another one: leumi.co.il is Bank Leumi's, not "1 letter off Leumit".
For any other owner, in this order:
  strong  fakeGovernmentSite     writes gov.il into a name that isn't under gov.il   police-gov-il.online
                                 (fake_government.py - no brand is named, so it comes first)
  strong  brandWrongEnding       the brand's exact name, another ending          paypal.co
  strong  brandLookAlike          the same after undoing look-alike letters       paypa1, pаypal, pay-pal
  strong  brandTypo               1 letter off a long brand (6+ letters)          paypall, paypla
  strong  brandWithSecurityWord   the brand + a phishing word in the name         paypal-verify.com
  medium  brandNearTypo           2 letters off a very long brand (9+ letters)
  medium  brandInName             the brand in the name or subdomain, nothing else  paypal-fees-guide.com
For the recipient's company (recipient_company.py) the look-alike codes become "yourCompanyLookAlike".
Worst cases handled:
  - short brands (5 letters or less) only count as a whole word or with a known add-on
    (apple, appleid, apple-support - but not pineapple; ups but not groups / upstairs)
  - the same for brand words that are also ordinary words or surnames ("commonWords" in brands.json):
    ledger-wallet.com counts, dailyledger.com doesn't
  - "1-2 letters off" only for long brands, so apply.com is not "apple"
  - hyphens and dots inside the name are ignored too: pay-pal.com, p.aypal.com

  all_brands(all_headers)          → brands.json + the recipient's company
  domain_findings(parts, brands)   → findings for one web address (strongest first, at most 2)
  is_owned_by(parts, brand)        → is this web address really the brand's?

Called by:  ../link_risk/check_brand_lookalike.py, ../link_risk/score_links.py (all_brands),
            ../sender_risk/score_sender.py (all_brands), ../sender_risk/check_sender_domain.py,
            ../sender_risk/check_display_name.py (is_owned_by)
Uses:       look_alike_letters.py, letters_apart.py, recipient_company.py, risk_lists.py, risk_levels.py,
            fake_government.py
"""

import re

from risk_common.fake_government import pretends_government
from risk_common.letters_apart import letters_apart
from risk_common.look_alike_letters import skeleton
from risk_common.recipient_company import recipient_brands
from risk_common.risk_levels import finding
from risk_common.risk_lists import COMMON_DATA, read_json, read_list

SHORT_BRAND = 5        # letters - shorter brands need a whole-word match
TYPO_BRAND = 6         # letters - from here, 1 letter off counts
LONG_TYPO_BRAND = 9    # letters - from here, 2 letters off counts (as medium)
SHORT_ADD_ONS = {"id", "support", "secure", "login", "signin", "account", "accounts", "bank", "online",
                 "pay", "mail", "help", "service", "verify", "update", "app", "store", "web", "portal"}
COUNTRY_ENDING = re.compile(r"^(?:[a-z]{2}|(?:co|com|net|org|gov|ac|edu|ne|or)\.[a-z]{2})$")


def all_brands(all_headers: list[dict]) -> list[dict]:
    return read_json(COMMON_DATA / "brands.json")["brands"] + recipient_brands(all_headers)


def is_owned_by(parts, brand: dict) -> bool:
    if parts.owner in brand["domains"]:
        return True
    return bool(brand.get("countryEndings")) and parts.name in brand["words"] and COUNTRY_ENDING.match(parts.ending) is not None


def domain_findings(parts, brands: list[dict]) -> list[dict]:
    if any(is_owned_by(parts, brand) for brand in brands if not brand.get("isRecipient")):
        return []                         # a real brand's own domain - never a look-alike of another brand
    found = [finding("fakeGovernmentSite", "strong", owner=parts.owner)] if pretends_government(parts) else []
    for brand in brands:
        if not is_owned_by(parts, brand):
            found += findings_for_brand(brand, parts)
    strong = [item for item in found if item["strength"] == "strong"]
    return strong[:2] if strong else found[:2]


def findings_for_brand(brand: dict, parts) -> list[dict]:
    look_alike_code = "yourCompanyLookAlike" if brand.get("isRecipient") else None
    name = parts.readable_name
    whole = name.replace("-", "").replace(".", "")
    tokens = [token for token in re.split(r"[-.]", name) if token]

    for word in brand["words"]:
        word_skeleton = skeleton(word)

        if name == word:
            return [finding(look_alike_code or "brandWrongEnding", "strong", brand=brand["name"], owner=parts.owner)]
        if whole == word:   # pay-pal, p.aypal - the brand with hyphens or dots put in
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

        if contains_brand(word, whole, tokens, word in brand.get("commonWords", ())):
            security_word = first_security_word(whole)
            if security_word:
                return [finding("brandWithSecurityWord", "strong", brand=brand["name"], word=security_word, owner=parts.owner)]
            return [finding("brandInName", "medium", brand=brand["name"], owner=parts.owner)]

        sub = ".".join(parts.subdomains).lower()
        if sub and contains_brand(word, sub.replace("-", "").replace(".", ""), re.split(r"[-.]", sub),
                                  word in brand.get("commonWords", ())):
            return [finding("brandInName", "medium", brand=brand["name"], owner=parts.owner)]
    return []


def contains_brand(word: str, whole: str, tokens: list[str], whole_word_only: bool = False) -> bool:
    if len(word) > SHORT_BRAND and not whole_word_only:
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
    for word in sorted(read_list(COMMON_DATA / "security_words.txt"), key=len, reverse=True):
        if word in whole:
            return word
    return None
