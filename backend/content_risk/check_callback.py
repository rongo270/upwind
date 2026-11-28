"""Check: a "CALL US TO CANCEL" scam (callback phishing) - English and Hebrew.
The email says you were charged (a renewal, an order, an invoice) and gives a PHONE NUMBER to cancel it. There
is often no link and no file at all - the trap is the call, where a fake "agent" takes your card or your
computer. So the phrase lists alone don't see it; this check looks for the three parts together:
  1. a phone number (9-15 digits)  +  a word for calling right next to it      "call +1 (808) 555-0143"
  2. "cancel / didn't authorize / dispute" anywhere in the email               "If you did not authorize"
  3. money: an amount or "charged"                                             "$489.99", "חויבת"
  strong  callbackScam   "Call us to cancel - and you were charged {phone}"
A real bank's fraud alert can look the same; it comes from the bank's own known domain, so the whole-email
grade lowers its wording one level (../verdict/trust.py).

Called by:  score_content.py
Uses:       ../risk_common/risk_levels.py
"""

import re

from risk_common.risk_levels import finding

PHONE = re.compile(r"(?<![\w/.,])(?:\+\d{1,3}[\s.-]?)?(?:\(\d{1,4}\)[\s.-]?)?\d{2,4}(?:[\s.-]\d{2,4}){1,4}(?![\w/])")
CALL_WORDS = re.compile(r"\b(?:call|phone|dial|helpline|hotline|toll[- ]free|billing department|support line|contact us)\b"
                        r"|התקשר|התקשרו|התקשרי|חייג|חייגו|חייגי|טלפון|מוקד", re.IGNORECASE)
CANCEL_WORDS = re.compile(r"\b(?:did not authori[sz]e|didn't authori[sz]e|did not make|didn't make|unauthori[sz]ed|"
                          r"to cancel|cancel (?:this|the|your|it)|cancellation|dispute|if this wasn't you|"
                          r"if this was not you|not you)\b|לביטול|לבטל את|לא ביצעת|לא אישרת|לא ביצעתם", re.IGNORECASE)
MONEY = re.compile(r"[$€£₪]\s?\d|\d[\d,.]*\s?(?:usd|eur|gbp|ils|ש\"ח|ש״ח|₪)|\b(?:charged|debited|renewed|renewal)\b"
                   r"|חויבת|חויב|חיוב", re.IGNORECASE)
NEAR = 80             # characters between the phone number and the word for calling
DIGITS = (9, 15)      # how many digits a phone number has


def check_callback(pieces, context) -> tuple[list, list]:
    texts = [piece.clean.original for piece in pieces]
    whole = "\n".join(texts)
    if not CANCEL_WORDS.search(whole) or not MONEY.search(whole):
        return [], []
    for piece in pieces:
        text = piece.clean.original
        for match in PHONE.finditer(text):
            digits = sum(ch.isdigit() for ch in match.group())
            if not DIGITS[0] <= digits <= DIGITS[1]:
                continue
            around = text[max(0, match.start() - NEAR):match.end() + NEAR]
            if CALL_WORDS.search(around):
                marks = [piece.highlight(match.start(), match.end(), "strong", "callbackScam")] if piece.shown else []
                return [finding("callbackScam", "strong", phone=match.group().strip())], marks
    return [], []
