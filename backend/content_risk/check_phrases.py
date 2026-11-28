"""Check: the PHRASES phishing uses, in English and Hebrew (data/phrases_en.txt, data/phrases_he.txt).

Each KIND found is ONE finding, with up to 3 of the phrases found as examples.
KIND_STRENGTHS - how strong each kind is (the grading itself: ../risk_common/risk_levels.py):
  strong  asksForPrivateData  card number / CVV / ID number / bank password / "send me the code you received"
  strong  lotteryScam         "you won $1,500,000 USD in the international lottery", inheritance, "next of kin"
  strong  prizeClaim          "you have won an iPhone", "claim your prize" - a real raffle's mail from a confirmed
                              sender is lowered later, by the whole-email verdict
  medium  rewardOffer         "get your reward", "your free gift is waiting", "collect your bonus"
  medium  asksForLogin        "verify your account", "your password expires", "your mailbox is full"
  medium  threatens           "your account will be suspended", "unusual sign-in activity", "legal action"
  medium  moneyTrick          "our bank details have changed", gift cards + send the codes, pay in bitcoin
  medium  bossFraud           "are you available?", "keep this between us", "I need a favor"
  medium  fakeDelivery        "your package could not be delivered", "customs fee unpaid"
  weak    hurries             "within 24 hours", "urgent", "final notice"   (newsletters use these too)
  weak    genericGreeting     "Dear customer"
  weak    clickHere           "click here", "open the attachment"
  weak    scanQrCode          "scan the QR code" (shops print QR codes too - alone it is only a note)
A phrase cancelled by "never" / "not" doesn't count ("we will NEVER ask for your password") - negation.py.
A phrase found only in "> quoted" lines (content_text.py) counts ONE LEVEL LOWER (strong → medium → weak),
and never makes a combination.

COMBINATIONS - two kinds ANYWHERE in the email (not only in one sentence) that together are one strong sign:
  strong  rewardWithClick     a reward + "click here" - "Your free gift is waiting. … Click here."
  strong  qrCodeLogin         a QR code + a login request - "re-register MFA: scan the QR code" (quishing)
  (the two kinds are then shown as this one reason, and their marks become strong)

  check_phrases(pieces, context) → (findings, highlights)

Called by:  score_content.py
Uses:       phrase_patterns.py, negation.py, content_text.py, ../risk_common/risk_levels.py, ../email_parsing/limits.py
"""

from content_risk.content_text import example_text
from content_risk.negation import is_negated
from content_risk.phrase_patterns import kind_patterns
from email_parsing.limits import MAX_EXAMPLES, MAX_MATCHES_PER_KIND
from risk_common.risk_levels import finding

KIND_STRENGTHS = {
    "asksForPrivateData": "strong",
    "lotteryScam": "strong",
    "asksForLogin": "medium",
    "threatens": "medium",
    "moneyTrick": "medium",
    "bossFraud": "medium",
    "prizeClaim": "strong",
    "rewardOffer": "medium",
    "fakeDelivery": "medium",
    "hurries": "weak",
    "genericGreeting": "weak",
    "clickHere": "weak",
    "scanQrCode": "weak",
}
STRENGTH_ORDER = ["strong", "medium", "weak"]
ONE_LOWER = {"strong": "medium", "medium": "weak", "weak": "weak"}
COMBINATIONS = {("rewardOffer", "clickHere"): "rewardWithClick", ("scanQrCode", "asksForLogin"): "qrCodeLogin"}


def check_phrases(pieces, context) -> tuple[list, list]:
    findings, highlights, examples_by_kind, outside_quotes = [], [], {}, set()
    for kind, pattern in kind_patterns().items():          # → phrase_patterns.py
        examples, best = {}, None
        for piece in pieces:
            strength = KIND_STRENGTHS.get(kind, "weak")
            if piece.quoted:
                strength = ONE_LOWER[strength]
            text = piece.clean.text
            for count, match in enumerate(pattern.regex.finditer(text)):
                if count >= MAX_MATCHES_PER_KIND:
                    break
                if is_negated(text, match.start(), match.end(), pattern.words_of(match)):   # → negation.py
                    continue
                start, end = piece.clean.original_span(match.start(), match.end())
                example = example_text(piece.clean.original[start:end])
                examples.setdefault(example.casefold(), example)
                best = strength if best is None or STRENGTH_ORDER.index(strength) < STRENGTH_ORDER.index(best) else best
                if not piece.quoted:
                    outside_quotes.add(kind)
                if piece.shown:
                    highlights.append(piece.highlight(start, end, strength, kind))
        if examples:
            examples_by_kind[kind] = list(examples.values())
            findings.append(finding(kind, best, phrases=quoted(examples_by_kind[kind])))
    return combine(findings, highlights, examples_by_kind, outside_quotes)


def combine(findings: list, highlights: list, examples_by_kind: dict, outside_quotes: set) -> tuple[list, list]:
    for (first, second), code in COMBINATIONS.items():
        if first in outside_quotes and second in outside_quotes:
            examples = examples_by_kind[first][:2] + examples_by_kind[second][:1]
            findings = [item for item in findings if item["code"] not in (first, second)]
            findings.append(finding(code, "strong", phrases=quoted(examples)))
            highlights = [{**mark, "strength": "strong"} if mark["code"] in (first, second) else mark
                          for mark in highlights]
    return findings, highlights


def quoted(examples: list[str]) -> str:
    return ", ".join(f'"{example}"' for example in examples[:MAX_EXAMPLES])
