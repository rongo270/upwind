"""Tests for the wording check (backend/content_risk/): every kind of phishing phrase must be found, in
English AND Hebrew, through the usual tricks - AND normal emails (receipts, newsletters, bank notices that
say "we will never ask…", signups) must not be called risky. False alarms are bugs too."""

import re
import socket
import time
from pathlib import Path

import pytest

from content_risk.check_phrases import KIND_STRENGTHS
from content_risk.phrase_patterns import kind_patterns
from email_parsing.limits import MAX_EXAMPLE_CHARS, MAX_EXAMPLES, MAX_HIGHLIGHTS
from email_parsing.split_email import split_email

ZERO_WIDTH_SPACE = chr(0x200B)
ZERO_WIDTH_NON_JOINER = chr(0x200C)
ZERO_WIDTH_JOINER = chr(0x200D)
NO_BREAK_SPACE = chr(0x00A0)
TEXTS_JS = Path(__file__).parents[2] / "frontend" / "language" / "texts.js"
PHRASE_FILES = Path(__file__).parents[1] / "content_risk" / "data"


def scan(body: str, subject: str = "Hello") -> dict:
    email = f"From: a@example.com\nSubject: {subject}\nContent-Type: text/plain; charset=utf-8\n\n{body}"
    return split_email(email.encode())


def wording_of(body: str, subject: str = "Hello") -> dict:
    return scan(body, subject)["wording"]


def codes(wording: dict) -> set[str]:
    return {reason["code"] for reason in wording["reasons"]}


# ---------- every kind is found - English ----------

@pytest.mark.parametrize("body, code", [
    ("Please verify your account to continue.", "asksForLogin"),
    ("Your password expires today.", "asksForLogin"),
    ("Your mailbox is full.", "asksForLogin"),
    ("Log in to restore your access.", "asksForLogin"),
    ("Reply with your credit card number and CVV.", "asksForPrivateData"),
    ("Please send me the verification code you received.", "asksForPrivateData"),
    ("Your account has been suspended.", "threatens"),
    ("We detected unusual sign-in activity.", "threatens"),
    ("Our bank details have changed, use the new account for payment.", "moneyTrick"),
    ("Please pay with bitcoin.", "moneyTrick"),
    ("Buy gift cards for me and send me pictures of the codes.", "moneyTrick"),
    ("Are you available? I need a quick favor.", "bossFraud"),
    ("Please keep this between us.", "bossFraud"),
    ("Congratulations! You have won an iPhone 15.", "prizeClaim"),
    ("You are our lucky winner!", "prizeClaim"),
    ("Your free gift is waiting.", "rewardOffer"),
    ("Collect your bonus now.", "rewardOffer"),
    ("To receive your prize, just pay a small shipping fee.", "moneyTrick"),
    ("You have won $1,500,000.00 USD in the international lottery.", "lotteryScam"),
    ("You are the beneficiary of the late Mr. Smith.", "lotteryScam"),
    ("Your package could not be delivered.", "fakeDelivery"),
    ("The customs fee is unpaid.", "fakeDelivery"),
    ("Please respond within 24 hours.", "hurries"),
    ("Dear customer, hello.", "genericGreeting"),
    ("Dear PayPal customer, hello.", "genericGreeting"),
    ("Click here to continue.", "clickHere"),
])
def test_english_phrases_are_found(body, code):
    wording = wording_of(body)
    assert code in codes(wording), wording
    assert wording["level"] == {"strong": "high", "medium": "medium", "weak": "low"}[KIND_STRENGTHS[code]]


# ---------- every kind is found - Hebrew ----------

@pytest.mark.parametrize("body, code", [
    ("אנא אמת את החשבון שלך.", "asksForLogin"),
    ("אמתי את החשבון שלך.", "asksForLogin"),                       # female form
    ("היכנסו לחשבונכם כדי לאמת את הפרטים.", "asksForLogin"),          # plural + prefix ל
    ("הסיסמה שלך תפוג היום.", "asksForLogin"),
    ("הסִיסְמָה שלך תפוג היום.", "asksForLogin"),                      # niqqud
    ("שלחו לנו את מספר כרטיס האשראי.", "asksForPrivateData"),
    ("שלח לי את קוד האימות שקיבלת.", "asksForPrivateData"),
    ("נא לשלוח מספר תעודת זהות.", "asksForPrivateData"),
    ("חשבונך יושעה.", "threatens"),
    ("זוהתה פעילות חשודה בחשבונך.", "threatens"),
    ("פרטי חשבון הבנק שלנו השתנו.", "moneyTrick"),
    ("קנה כרטיסי מתנה בשבילי.", "moneyTrick"),
    ("אתה זמין? צריך ממך טובה קטנה.", "bossFraud"),
    ("שמרו את זה בינינו.", "bossFraud"),
    ("מזל טוב! זכית באייפון.", "prizeClaim"),
    ("אתה הזוכה המאושר!", "prizeClaim"),
    ("המתנה שלך ממתינה.", "rewardOffer"),
    ("קבלו את הבונוס שלכם.", "rewardOffer"),
    ("רק לשלם דמי משלוח סמליים.", "moneyTrick"),
    ("זכית ב-1,000,000 דולר בהגרלת הלוטו.", "lotteryScam"),
    ("אתה היורש היחיד של המנוח.", "lotteryScam"),
    ("החבילה שלך לא נמסרה.", "fakeDelivery"),
    ("דמי מכס שלא שולמו.", "fakeDelivery"),
    ("יש לפעול תוך 24 שעות.", "hurries"),
    ("לקוח יקר, שלום.", "genericGreeting"),
    ("לחצו כאן לאישור.", "clickHere"),
])
def test_hebrew_phrases_are_found(body, code):
    wording = wording_of(body)
    assert code in codes(wording), wording


def test_every_kind_has_english_and_hebrew_lines():
    for file_name in ("phrases_en.txt", "phrases_he.txt"):
        sections = set(re.findall(r"^\[(\w+)\]", (PHRASE_FILES / file_name).read_text("utf-8"), re.MULTILINE))
        assert sections == set(KIND_STRENGTHS), (file_name, sections ^ set(KIND_STRENGTHS))
    assert set(kind_patterns()) == set(KIND_STRENGTHS)


def test_every_reason_has_an_english_and_a_hebrew_text():
    texts = TEXTS_JS.read_text("utf-8")
    for code in [*KIND_STRENGTHS, "rewardWithClick", "brandWordLookAlike", "mixedAlphabetWord", "hiddenCharactersInWords"]:
        assert texts.count(f"reason{code[0].upper()}{code[1:]}:") == 2, code


# ---------- prizes and rewards (Ron: "you won" is High; a reward + an action is High) ----------

@pytest.mark.parametrize("body", [
    "Congratulations! You have won an iPhone 15.",                               # "you won" alone
    "מזל טוב! זכית באייפון.",
    "Click here to get your reward.",                                            # reward + click, one sentence
    "Your free gift is waiting for you.\n\nThanks for being with us.\n\nClick here.",   # far apart
    "המתנה שלך ממתינה. לחצו כאן.",
    "Your free gift is waiting. Just pay a small shipping fee.",                  # reward + a fee
])
def test_prizes_and_rewards_with_an_action_are_high(body):
    assert wording_of(body)["level"] == "high", wording_of(body)


def test_a_reward_and_a_click_become_one_reason():
    wording = wording_of("Your free gift is waiting. Click here.")
    assert codes(wording) == {"rewardWithClick"}
    assert wording["reasons"][0]["values"]["phrases"] == '"Your free gift is waiting", "Click here"'
    assert {mark["strength"] for mark in wording["highlights"]} == {"strong"}


@pytest.mark.parametrize("body", ["Your free gift is waiting.", "קבלו את הבונוס שלכם."])
def test_a_reward_alone_is_medium(body):
    assert wording_of(body)["level"] == "medium"


# ---------- the tricks that hide words ----------

@pytest.mark.parametrize("body", [
    "VERIFY YOUR ACCOUNT",
    "verify your acc0unt",                       # zero for o
    "vеrify your account",                       # Cyrillic е
    "ｖｅｒｉｆｙ ｙｏｕｒ ａｃｃｏｕｎｔ",           # full-width letters
    "v e r i f y your account",                  # letters with spaces
    "verify\n   your\n   account",               # broken over lines
    "verify ___ your account",                   # signs in between
    "please confirm the details of your account",  # up to 3 words in between
])
def test_disguised_phrases_are_found(body):
    assert "asksForLogin" in codes(wording_of(body))


def test_words_disguised_inside_the_text():
    wording = wording_of("Your PаyPal password")          # Cyrillic а → looks like PayPal
    assert wording["level"] == "high" and "brandWordLookAlike" in codes(wording)
    assert "mixedAlphabetWord" in codes(wording_of("Your pаssword"))
    assert "hiddenCharactersInWords" in codes(wording_of(f"Your pass{ZERO_WIDTH_SPACE}word"))


def test_the_phishing_can_hide_in_the_html_version():
    email = ('From: a@example.com\nContent-Type: multipart/alternative; boundary="B"\n\n'
             "--B\nContent-Type: text/plain\n\nHello, nothing to see here.\n"
             "--B\nContent-Type: text/html\n\n<p>Your account has been suspended. Verify your account.</p>\n--B--\n")
    wording = split_email(email.encode())["wording"]
    assert wording["level"] == "high" and {"threatens", "asksForLogin"} <= codes(wording)
    assert wording["highlights"] == []          # not in the Content tab's text, so nothing to mark there


def test_the_subject_is_read_too():
    assert "threatens" in codes(wording_of("Hello", subject="Your account has been suspended"))


# ---------- "never" cancels, "if" brings it back ----------

@pytest.mark.parametrize("body", [
    "We will never ask for your password or card number.",
    "PayPal will never ask you to verify your account by email.",
    "Your account has not been suspended.",
    "Do not share the verification code with anyone.",
    "לעולם לא נבקש ממך לאמת את החשבון במייל.",
    "חשבונך לא יושעה.",
])
def test_never_cancels_a_phrase(body):
    assert wording_of(body)["level"] == "low", wording_of(body)


@pytest.mark.parametrize("body", [
    "If you do not verify your account within 24 hours, it will be closed.",
    "אם לא תאמתו את החשבון, הוא ייחסם.",
])
def test_a_condition_is_still_a_threat(body):
    assert wording_of(body)["level"] == "high", wording_of(body)


# ---------- normal emails stay LOW ----------

@pytest.mark.parametrize("body", [
    "Your order has been delivered. Card number ending in 1234.",
    "Only 24 hours left! Click here to shop the sale.",
    "Buy gift cards for the holidays and save 20%.",
    "Thanks for signing up! Please confirm your email address.",
    "You have been selected for the next interview round.",
    "Your lottery ticket won $5.",
    "Add a new beneficiary to transfer funds.",
    "This email is confidential and intended only for the recipient.",
    "Are you available for a call tomorrow at 10?",
    "Log in to update your preferences.",
    "Your coupon code is SALE20.",
    "> Please verify your account\n\nThanks, that was the phishing email I got.",   # quoted from an earlier email
    "Read more at https://verify-your-account.example/help",                         # words in a link
    "ההזמנה שלך נשלחה ותגיע תוך 3 ימים.",
    "דמי משלוח בסך 20 ש\"ח.",
    "לקוחות יקרים, המבצע מתחיל היום.",
    "קוד הקופון שלך: SALE20",
    "כרטיס הטיסה שלך נשלח.",
    "האמת את החשבון הזה לא מעניינת אותי.",                          # "אמת" = truth
    "היכנסו לאתר כדי לבטל את המינוי.",                               # newsletter footer
    "שלחתי לך את זה בGmail.",                                        # Hebrew prefix on an English word
    f"Family photos 👨{ZERO_WIDTH_JOINER}👩 are here.",              # emoji joiner
    f"Our news{ZERO_WIDTH_NON_JOINER}{NO_BREAK_SPACE}{ZERO_WIDTH_NON_JOINER}{NO_BREAK_SPACE} this week",  # preheader padding
])
def test_normal_emails_stay_low(body):
    wording = wording_of(body)
    assert wording["level"] == "low", wording


# ---------- what is shown and marked ----------

def test_marks_point_at_the_real_words_even_after_emoji():
    body = "😀 Hi! Your account will be suspended. 😀 Verify your acc0unt."
    result = scan(body)
    text16 = result["content"]["text"].encode("utf-16-le")
    marked = [text16[2 * mark["start"]:2 * mark["end"]].decode("utf-16-le") for mark in result["wording"]["highlights"]]
    assert marked == ["Your account will be suspended", "Verify your acc0unt"]


def test_marks_never_overlap_and_are_limited():
    body = "Your account will be suspended, verify your account. " * 1000
    marks = wording_of(body)["highlights"]
    assert 0 < len(marks) <= MAX_HIGHLIGHTS
    assert all(first["end"] <= second["start"] for first, second in zip(marks, marks[1:]))


def test_examples_are_few_and_short():
    body = " ".join(f"Your account{' really' * n} will be suspended." for n in range(3)) + " Verify your " + "x" * 500
    for reason in wording_of(body)["reasons"]:
        phrases = reason["values"].get("phrases", "")
        assert phrases.count('"') <= 2 * MAX_EXAMPLES
        assert all(len(example) <= MAX_EXAMPLE_CHARS + 1 for example in re.findall(r'"([^"]*)"', phrases))


def test_pasted_text_is_checked_too():
    wording = split_email("Dear customer, your account has been suspended. Verify your account.".encode())["wording"]
    assert wording["level"] == "high" and wording["highlights"]


# ---------- worst cases ----------

@pytest.mark.parametrize("body", [
    "verify your account " * 60_000,             # 1 MB - cut to the limit
    "verify " * 20_000,                          # the start of a phrase, never finished
    "!" * 100_000,
    "1,234,567.89 " * 8_000,
    "a " * 50_000,                               # single letters with spaces
    "x" * 100_000,
    ("pass" + ZERO_WIDTH_SPACE + "word ") * 10_000,
    "ווווהחשבון שלך יושעה " * 5_000,
])
def test_giant_and_strange_texts_are_fast(body):
    started = time.monotonic()
    wording_of(body)
    assert time.monotonic() - started < 5


def test_never_uses_the_internet(monkeypatch):
    def no_internet(*args, **kwargs):
        raise AssertionError("tried to use the internet")
    monkeypatch.setattr(socket, "create_connection", no_internet)
    monkeypatch.setattr(socket.socket, "connect", no_internet)
    monkeypatch.setattr(socket, "getaddrinfo", no_internet)
    assert wording_of("Your account has been suspended. Verify your account.")["level"] == "high"


def test_a_crashing_check_does_not_break_the_scan(monkeypatch):
    import content_risk.score_content as score_content

    def broken_check(pieces, context):
        raise RuntimeError("bug in a check")
    monkeypatch.setattr(score_content, "CHECKS", [broken_check, *score_content.CHECKS])
    assert wording_of("Your account has been suspended. Verify your account.")["level"] == "high"


def test_an_email_without_text():
    wording = split_email(b"From: a@example.com\nSubject: nothing\n")["wording"]
    assert wording == {"level": "low", "reasons": [], "highlights": []}


# ---------- added 28/11/2026: scams the fresh test emails showed the lists missed ----------

@pytest.mark.parametrize("body, code", [
    ("Thank you for renewing. Amount charged: $489.99. If you did not authorize this renewal, call our billing "
     "department within 24 hours: +1 (808) 555-0143", "callbackScam"),                               # bad55
    ("חויבת בסך 899 ש\"ח עבור חידוש המנוי. לביטול התקשרו למוקד: 03-555-0143", "callbackScam"),
    ("Re-register your multi-factor authentication: scan the QR code with your phone to keep access to "
     "Outlook.", "qrCodeLogin"),                                                                      # bad46
    ("I changed banks this month. Can you please update my salary deposit before the next payroll run?",
     "moneyTrick"),                                                                                   # bad62
    ("You have an unpaid toll of 37.20 ILS.", "moneyTrick"),
    ("Your mailbox has reached 98% of its allocated space. Please reconfirm your allocation.", "asksForLogin"),
    ("6 held messages will be deleted in 72 hours. Release messages.", "threatens"),                  # bad50
    ("נרשם לחובתך דוח מהירות. אי תשלום יגרור תוספת פיגורים והגבלת רישיון הנהיגה.", "threatens"),       # bad51
    ("יש להסדיר את התשלום תוך 48 שעות כדי למנוע את השבתת הרכב.", "moneyTrick"),                        # bad61
    ("על מנת להמשיך להשתמש בשירות, יש להשלים את תהליך הזיהוי שהתחלת.", "asksForLogin"),               # evade12
])
def test_new_scam_kinds_are_found(body, code):
    assert code in codes(wording_of(body)), wording_of(body)


@pytest.mark.parametrize("body", [
    "Scan the QR code to download our app and get 10% off.",            # a QR code alone is only a note
    "Questions about your order? Call us at +1 (800) 555-0100.",         # a phone number, no "cancel" + charge
    "Your invoice INV-30512 is attached. Payment is due by 15/12.",
    "תודה שהזמנת! לשאלות אפשר להתקשר למוקד: 03-555-0100",
])
def test_normal_qr_codes_phone_numbers_and_invoices_stay_low(body):
    assert wording_of(body)["level"] == "low", wording_of(body)


def test_a_request_hidden_in_quoted_lines_counts_fully():
    """A short "please take care of it today" + the whole lure in "> quoted" lines (evade7)."""
    body = ("Dana, see below - please take care of it today, thanks.\n\n"
            "> Your vendor account will be suspended unless you sign in within 24 hours.\n"
            "> Failure to verify will result in all pending payments being frozen.")
    assert wording_of(body)["level"] != "low", wording_of(body)


def test_quoted_lines_of_a_real_reply_count_one_level_lower():
    own = " ".join(["We received the shipment and everything looks fine, thanks for the quick handling."] * 4)
    body = own + "\n\n> Your account will be suspended if you do not reply."
    wording = wording_of(body)
    assert wording["level"] == "low" and {r["strength"] for r in wording["reasons"]} <= {"weak"}, wording


@pytest.mark.parametrize("body, code", [
    ("כדי לקבל את הכסף לחשבון הבנק שלך, יש לאשר את ההעברה תוך 24 שעות.", "moneyTrick"),     # bad26 (Bit)
    ("Kindly settle the attached invoice today to avoid a hold on your shipments.", "moneyTrick"),  # evade8
])
def test_money_waiting_and_pay_today_are_found(body, code):
    assert code in codes(wording_of(body)), wording_of(body)
