"""Tests for the whole-email grade (backend/verdict/): one score 0-100 + one level for the whole email.

Part 1 - the RULES, on made-up results (fast, and every combination can be tried):
   the example table from the design · the promises (a new sign never lowers the grade, a missing part
   never lowers it, the same sign twice counts once, always 0-100) · stories · smoking guns · the ranking ·
   "not checked".
Part 2 - REAL emails, built here (all addresses .example):
   CEO fraud with no link and no file → Very High · the trusted-sender discount and every way to abuse it.
"""

import copy
import itertools

import pytest

from conftest import split_sample
from email_parsing.split_email import split_email
from risk_common.risk_levels import decide_level, finding
from verdict.grade_rules import level_of
from verdict.score_email import score_email

PLAIN_TEXT = ("Hi Dana, the weekly team meeting moved to Thursday at ten. "
              "Please bring the budget notes and the plan for next year.")

# Made-up signs, with the real codes and strengths of the checks.
FAKE_BRAND_SENDER = ("brandNameWrongAddress", "strong")
REPLY_TO_FREE_MAIL = ("replyToFreeMail", "strong")
REPLY_TO_OTHER_DOMAIN = ("replyToOtherDomain", "medium")
ASKS_FOR_LOGIN = ("asksForLogin", "medium")
THREATENS = ("threatens", "medium")
BOSS_FRAUD = ("bossFraud", "medium")
MONEY_TRICK = ("moneyTrick", "medium")
PRIVATE_DATA = ("asksForPrivateData", "strong")
HURRIES = ("hurries", "weak")
CLICK_HERE = ("clickHere", "weak")
LOOK_ALIKE_LINK = ("brandLookAlike", "strong")
TEXT_SHOWS_OTHER_SITE = ("textShowsOtherSite", "strong")
SHORTENER = ("shortener", "medium")
PLAIN_HTTP = ("plainHttp", "weak")
DISGUISED_PROGRAM = ("disguisedProgram", "strong")
MACROS = ("officeMacros", "strong")
PDF_SCRIPT = ("pdfJavaScript", "strong")
ARCHIVE = ("fileIsArchive", "medium")
LOCKED = ("lockedArchive", "medium")


def check(*signs) -> dict:
    """One check's result, as the real checks give it: a level + reasons."""
    reasons = [finding(code, strength) for code, strength in signs]
    return {"level": decide_level(reasons), "reasons": reasons}


def made_up(sender=(), wording=(), links=(), files=(), text=PLAIN_TEXT, html="", warnings=(), is_cut=False) -> dict:
    """A made-up result of split_email, with only what the grade reads.
    sender=None → pasted text (no sender).  links / files: one tuple of signs per link / file."""
    return {
        "sender": None if sender is None else check(*sender),
        "wording": check(*wording),
        "links": [{"realUrl": f"https://site{number}.example/", "scheme": "https", "hostAscii": f"site{number}.example",
                   "foundIn": [{"where": "text"}], "risk": check(*signs)} for number, signs in enumerate(links, 1)],
        "files": [{"name": f"file{number}.pdf", "isEmail": False, "risk": check(*signs)}
                  for number, signs in enumerate(files, 1)],
        "content": {"text": text, "source": "text" if text else "none", "isCut": is_cut},
        "readerView": {"html": html},
        "warnings": [{"code": code} for code in warnings],
    }


def grade(**parts) -> dict:
    return score_email(made_up(**parts))


def not_checked(verdict: dict) -> set[str]:
    return {item["code"] for item in verdict["notChecked"]}


# ---------- Part 1: the example table of the design ----------

@pytest.mark.parametrize("parts, score, level", [
    # a fake PayPal sender + "verify your account" + a PayPal look-alike link
    ({"sender": [FAKE_BRAND_SENDER], "wording": [ASKS_FOR_LOGIN], "links": [[LOOK_ALIKE_LINK]]}, 100, "veryHigh"),
    # CEO fraud, no links, no files: Reply-To to Gmail + "are you available? buy gift cards"
    ({"sender": [REPLY_TO_FREE_MAIL], "wording": [BOSS_FRAUD, MONEY_TRICK]}, 94, "veryHigh"),
    # CEO fraud with a weaker sender (Reply-To another domain)
    ({"sender": [REPLY_TO_OTHER_DOMAIN], "wording": [BOSS_FRAUD, MONEY_TRICK]}, 82, "veryHigh"),
    # a program disguised as a document, nothing else - a smoking gun
    ({"files": [[DISGUISED_PROGRAM]]}, 90, "veryHigh"),
    # a document with macros + "overdue invoice"
    ({"files": [[MACROS]], "wording": [MONEY_TRICK]}, 82, "veryHigh"),
    # pasted text (no sender at all): "account suspended, verify" + a look-alike link
    ({"sender": None, "wording": [THREATENS, ASKS_FOR_LOGIN], "links": [[LOOK_ALIKE_LINK]]}, 94, "veryHigh"),
    # a full story, but every part only Medium
    ({"sender": [REPLY_TO_OTHER_DOMAIN], "wording": [ASKS_FOR_LOGIN], "links": [[SHORTENER]]}, 86, "veryHigh"),
    # a gift-card request from a plain Gmail person (no disguise)
    ({"wording": [BOSS_FRAUD, MONEY_TRICK]}, 60, "high"),
    # only a PayPal look-alike link
    ({"links": [[LOOK_ALIKE_LINK]]}, 60, "high"),
    # login wording + a bit.ly link
    ({"wording": [ASKS_FOR_LOGIN], "links": [[SHORTENER]]}, 61, "high"),
    # a newsletter with shortener links + "hurry"
    ({"wording": [HURRIES], "links": [[SHORTENER], [SHORTENER], [PLAIN_HTTP]]}, 30, "medium"),
    # a zipped invoice + "see attached"
    ({"wording": [CLICK_HERE], "files": [[ARCHIVE]]}, 30, "medium"),
    # a normal email
    ({"links": [[]], "files": [[]]}, 0, "low"),
])
def test_the_design_examples(parts, score, level):
    verdict = grade(**parts)
    assert (verdict["score"], verdict["level"]) == (score, level), verdict


def test_an_empty_email_is_low_and_says_there_was_nothing_to_check():
    verdict = grade(text="")
    assert (verdict["score"], verdict["level"]) == (0, "low")
    assert "nothingToCheck" in not_checked(verdict)


def test_the_level_bands():
    assert [level_of(score) for score in (0, 24, 25, 49, 50, 79, 80, 100)] == \
           ["low", "low", "medium", "medium", "high", "high", "veryHigh", "veryHigh"]


def test_one_sign_of_each_strength_matches_the_parts_own_level():
    assert grade(links=[[LOOK_ALIKE_LINK]])["level"] == "high"                 # one strong sign → High (60)
    assert grade(links=[[SHORTENER]])["level"] == "medium"                     # one medium sign → Medium (30)
    assert grade(links=[[SHORTENER, ("freeHosting", "medium")]])["score"] == 60   # two medium → High
    assert grade(links=[[PLAIN_HTTP]])["score"] == 0                           # a weak note → nothing


def test_two_different_strong_signs_take_more_than_one():
    assert grade(links=[[LOOK_ALIKE_LINK]])["score"] == 60
    assert grade(links=[[LOOK_ALIKE_LINK, TEXT_SHOWS_OTHER_SITE]])["score"] == 70
    assert grade(links=[[LOOK_ALIKE_LINK], [TEXT_SHOWS_OTHER_SITE]])["score"] == 70   # on two links: the same
    assert grade(links=[[LOOK_ALIKE_LINK, LOOK_ALIKE_LINK]])["score"] == 60   # the same sign twice: once


# ---------- Part 1: the promises - tried on EVERY combination of the four parts ----------

# Each part, from nothing to the worst. Step 0 = missing, step 1 = present but clean (or only weak notes).
STEPS = {
    "sender": [None, (), (REPLY_TO_OTHER_DOMAIN,), (FAKE_BRAND_SENDER,), (FAKE_BRAND_SENDER, REPLY_TO_FREE_MAIL)],
    "wording": [(), (HURRIES,), (ASKS_FOR_LOGIN,), (PRIVATE_DATA,), (PRIVATE_DATA, ("lotteryScam", "strong"))],
    "links": [(), ((),), ((SHORTENER,),), ((LOOK_ALIKE_LINK,),), ((LOOK_ALIKE_LINK, TEXT_SHOWS_OTHER_SITE),)],
    "files": [(), ((),), ((ARCHIVE,),), ((MACROS,),), ((MACROS, PDF_SCRIPT),), ((DISGUISED_PROGRAM,),)],
}
PARTS = list(STEPS)


@pytest.fixture(scope="module")
def every_grade() -> dict:
    grades = {}
    for steps in itertools.product(*(range(len(STEPS[part])) for part in PARTS)):
        parts = {part: STEPS[part][step] for part, step in zip(PARTS, steps)}
        grades[steps] = grade(**parts)
    return grades


def test_the_score_is_always_0_to_100_and_matches_its_level(every_grade):
    for verdict in every_grade.values():
        assert 0 <= verdict["score"] <= 100
        assert verdict["level"] == level_of(verdict["score"])


def test_a_worse_part_never_lowers_the_grade(every_grade):
    for steps, verdict in every_grade.items():
        for index, part in enumerate(PARTS):
            if steps[index] + 1 < len(STEPS[part]):
                worse = steps[:index] + (steps[index] + 1,) + steps[index + 1:]
                assert every_grade[worse]["score"] >= verdict["score"], (part, steps)


def test_a_missing_part_counts_like_a_clean_one(every_grade):
    """Missing parts never lower the grade: no files = files with no warning signs (never an average)."""
    for steps, verdict in every_grade.items():
        for index in range(len(PARTS)):
            if steps[index] == 0:
                clean = steps[:index] + (1,) + steps[index + 1:]
                assert every_grade[clean]["score"] == verdict["score"]


def test_the_same_email_always_gets_the_same_grade():
    result = made_up(sender=[FAKE_BRAND_SENDER], wording=[ASKS_FOR_LOGIN], links=[[LOOK_ALIKE_LINK]])
    assert score_email(copy.deepcopy(result)) == score_email(copy.deepcopy(result))
    assert split_sample("01-simple-phishing.eml")["verdict"] == split_sample("01-simple-phishing.eml")["verdict"]


def test_one_bad_link_among_200_counts_fully():
    alone = grade(links=[[LOOK_ALIKE_LINK]])
    among_many = grade(links=[[]] * 199 + [[LOOK_ALIKE_LINK]])
    assert among_many["score"] == alone["score"] == 60
    assert among_many["areas"]["links"] == {"level": "high", "count": 200, "risky": 1, "lowered": False}


def test_200_links_with_only_notes_stay_low():
    assert grade(links=[[PLAIN_HTTP]] * 200)["level"] == "low"


def test_the_same_sign_twice_is_listed_once():
    verdict = grade(wording=[ASKS_FOR_LOGIN, ASKS_FOR_LOGIN])
    assert verdict["score"] == 30
    assert [sign["code"] for sign in verdict["topReasons"]] == ["asksForLogin"]


# ---------- Part 1: stories ----------

@pytest.mark.parametrize("parts, stories", [
    ({"wording": [ASKS_FOR_LOGIN], "links": [[SHORTENER]]}, ["linkPhishing"]),
    ({"wording": [MONEY_TRICK], "files": [[MACROS]]}, ["malware"]),
    ({"sender": [REPLY_TO_OTHER_DOMAIN], "files": [[ARCHIVE]]}, ["malware"]),
    ({"sender": [REPLY_TO_FREE_MAIL], "wording": [BOSS_FRAUD]}, ["scam"]),
    ({"sender": [FAKE_BRAND_SENDER], "wording": [ASKS_FOR_LOGIN], "links": [[LOOK_ALIKE_LINK]]}, ["linkPhishing", "scam"]),
    # one part alone is no story
    ({"links": [[LOOK_ALIKE_LINK]]}, []),
    ({"files": [[MACROS]]}, []),
    ({"sender": [FAKE_BRAND_SENDER]}, []),
    ({"wording": [PRIVATE_DATA]}, []),
    # a link + a fake sender, no lure: no story (no one is told to click)
    ({"sender": [FAKE_BRAND_SENDER], "links": [[LOOK_ALIKE_LINK]]}, []),
    # weak wording ("urgent", "click here") is not a lure
    ({"wording": [HURRIES, CLICK_HERE], "links": [[LOOK_ALIKE_LINK]]}, []),
])
def test_stories(parts, stories):
    assert grade(**parts)["stories"] == stories


def test_the_story_bonus_stops_at_20():
    verdict = grade(sender=[REPLY_TO_OTHER_DOMAIN], wording=[ASKS_FOR_LOGIN], links=[[SHORTENER]], files=[[ARCHIVE]])
    assert verdict["stories"] == ["linkPhishing", "malware", "scam"]
    assert verdict["score"] == 76 + 20                        # 100 × (1 − 0.7⁴) = 76, then +20, not +30


# ---------- Part 1: smoking guns ----------

@pytest.mark.parametrize("code", ["disguisedProgram", "doubleExtension", "nameHidesEnding", "programInside",
                                  "fakeLoginPage", "buildsFileInPage"])
def test_a_smoking_gun_file_is_very_high_by_itself(code):
    verdict = grade(files=[[(code, "strong")]])
    assert (verdict["score"], verdict["level"]) == (90, "veryHigh")


def test_other_strong_file_signs_are_high_not_very_high():
    assert grade(files=[[MACROS]])["level"] == "high"
    assert grade(files=[[("programInArchive", "strong")]])["level"] == "high"


# ---------- Part 1: the strongest signs, ranked ----------

def test_a_smoking_gun_comes_first():
    verdict = grade(sender=[FAKE_BRAND_SENDER], files=[[DISGUISED_PROGRAM]])
    assert verdict["topReasons"][0]["code"] == "disguisedProgram"
    assert verdict["topReasons"][0]["file"] == "file1.pdf"


def test_each_part_shows_its_strongest_sign_before_any_second_sign():
    many_sender_signs = [FAKE_BRAND_SENDER, REPLY_TO_FREE_MAIL, ("brandLookAlike", "strong"),
                         ("mixedAlphabets", "strong"), ("replyToLookAlike", "strong")]
    verdict = grade(sender=many_sender_signs, wording=[ASKS_FOR_LOGIN], links=[[LOOK_ALIKE_LINK]])
    first_three = [sign["area"] for sign in verdict["topReasons"][:3]]
    assert sorted(first_three) == ["links", "sender", "wording"]
    assert len(verdict["topReasons"]) == 5 and verdict["moreReasons"] == 2


def test_strong_signs_come_before_medium_ones():
    verdict = grade(wording=[ASKS_FOR_LOGIN], links=[[LOOK_ALIKE_LINK]])
    assert [sign["area"] for sign in verdict["topReasons"]] == ["links", "wording"]


def test_link_signs_say_which_link():
    verdict = grade(links=[[], [LOOK_ALIKE_LINK]])
    sign = verdict["topReasons"][0]
    assert (sign["link"], sign["url"]) == (2, "https://site2.example/")


def test_weak_notes_are_never_in_the_strongest_signs():
    verdict = grade(wording=[HURRIES, CLICK_HERE], links=[[PLAIN_HTTP]])
    assert verdict["topReasons"] == [] and verdict["moreReasons"] == 0


# ---------- Part 1: what couldn't be checked ----------

def test_pasted_text_says_the_sender_was_not_checked():
    assert "noSender" in not_checked(grade(sender=None))


def test_missing_or_unconfirmed_authentication_is_listed():
    assert "senderUnconfirmed" in not_checked(grade(sender=[("noAuthResults", "weak")]))
    assert "senderUnconfirmed" in not_checked(grade(sender=[("authUnconfirmed", "weak")]))
    assert "senderUnconfirmed" not in not_checked(grade(sender=[("senderConfirmed", "weak")]))


def test_files_not_fully_checked_are_named_at_most_three():
    verdict = grade(files=[[LOCKED]] * 5)
    item = next(item for item in verdict["notChecked"] if item["code"] == "filesNotFullyChecked")
    assert item["values"]["files"] == "file1.pdf, file2.pdf, file3.pdf"


def test_limits_reached_are_listed():
    assert "tooManyLinks" in not_checked(grade(warnings=["tooManyLinks"]))
    assert "textCut" in not_checked(grade(is_cut=True))


def test_a_crashed_check_is_listed():
    assert "checkFailed" in not_checked(grade(links=[[("checkCouldNotRun", "weak")]]))


def test_mostly_pictures_is_listed_but_tracking_pixels_are_not_pictures():
    banner = '<span class="md-blocked-image" style="width:600px;"></span>'
    pixel = '<span class="md-tracking-pixel" data-picture="1" data-link="1"></span>'
    assert "mostlyPictures" in not_checked(grade(html=banner, text="Big sale"))
    assert "mostlyPictures" in not_checked(grade(html='<img src="data:image/png;base64,AAAA">', text=""))
    assert "mostlyPictures" not in not_checked(grade(html=pixel, text="Big sale"))
    assert "mostlyPictures" not in not_checked(grade(html=banner, text=PLAIN_TEXT))


def test_the_samples_say_what_was_not_checked():
    assert "mostlyPictures" in not_checked(split_sample("20-tracking-pixels.eml")["verdict"])   # a 600×200 banner
    assert "mostlyPictures" in not_checked(split_sample("08-inline-image.eml")["verdict"])
    assert "noSender" in not_checked(split_sample("15-body-only-pasted.txt")["verdict"])
    assert "attachedEmail" in not_checked(split_sample("07-forwarded-email.eml")["verdict"])
    assert "filesNotFullyChecked" in not_checked(split_sample("21-risky-attachments.eml")["verdict"])


# ---------- Part 2: real emails ----------

def your_server_says_pass(domain: str, writer: str = "mx.receiver.example") -> str:
    """A received email whose top Authentication-Results says pass for {domain}.
    writer = the server that received it → believed. Any other writer → a fake "pass"."""
    return ("Received: from mail.sender.example (mail.sender.example [203.0.113.9])\n"
            "        by mx.receiver.example with ESMTPS id x1; Wed, 25 Nov 2026 10:00:00 +0000\n"
            f"Authentication-Results: {writer};\n"
            f"        spf=pass smtp.mailfrom={domain}; dkim=pass header.d={domain}; dmarc=pass header.from={domain}\n")


def scan(headers: str, body: str) -> dict:
    head = headers.strip("\n") + ("\nTo: dana@northwind.example\nSubject: Hello\nMIME-Version: 1.0\n"
                                  "Content-Type: text/plain; charset=utf-8\n")
    return split_email((head + "\n" + body).encode())


RAFFLE = "Congratulations, you have won the raffle prize! See the winners: https://raffle.example/winners"
# The discount is only for a WELL-KNOWN sender (trust.py rule 6) - eventbrite.com is one of the top 100,000 sites.
KNOWN_RAFFLE = "Congratulations, you have won the raffle prize! See the winners: https://www.eventbrite.com/winners"


def test_ceo_fraud_with_no_link_and_no_file_is_very_high():
    result = scan('From: "Avi Levi" <avi.levi@northwind.example>\nReply-To: avi.levi.office@gmail.com',
                  "Are you available? I need a favor urgently. Buy gift cards for me and send them, "
                  "keep this between us.")
    verdict = result["verdict"]
    assert verdict["level"] == "veryHigh", verdict
    assert "scam" in verdict["stories"]
    assert (verdict["areas"]["links"]["level"], verdict["areas"]["files"]["level"]) == ("none", "none")


def test_a_real_raffle_from_a_confirmed_sender_is_lowered_one_level():
    verdict = scan(your_server_says_pass("eventbrite.com") + "From: news@eventbrite.com", KNOWN_RAFFLE)["verdict"]
    assert verdict["areas"]["wording"] == {"level": "medium", "count": 0, "risky": 0, "lowered": True}
    assert (verdict["score"], verdict["level"]) == (30, "medium")
    assert "wordingLowered" in {note["code"] for note in verdict["notes"]}


def test_a_password_reset_from_a_confirmed_sender_is_low():
    verdict = scan(your_server_says_pass("atlassian.com") + "From: noreply@id.atlassian.com",
                   "You asked to reset your password. Reset your password now: https://id.atlassian.com/reset"
                   )["verdict"]
    assert (verdict["score"], verdict["level"]) == (0, "low"), verdict


def test_footer_links_to_well_known_brands_keep_the_discount():
    verdict = scan(your_server_says_pass("eventbrite.com") + "From: news@eventbrite.com",
                   KNOWN_RAFFLE + "\nFollow us: https://www.facebook.com/eventbrite")["verdict"]
    assert verdict["areas"]["wording"]["lowered"]


# How the discount can NOT be abused:

def test_an_unknown_domain_with_a_real_dmarc_gets_no_discount():
    """An attacker's own brand-new domain: real SPF / DKIM / DMARC, every link to itself (evade3)."""
    verdict = scan(your_server_says_pass("raffle.example") + "From: news@raffle.example", RAFFLE)["verdict"]
    assert not verdict["areas"]["wording"]["lowered"] and verdict["level"] == "high", verdict


def test_the_boss_from_a_confirmed_gmail_gets_no_discount():
    """A real gmail.com DMARC pass only proves it came from Gmail - not who wrote it (bad6, bad27)."""
    verdict = scan(your_server_says_pass("gmail.com") + 'From: "Avi Levi" <avi.levi.ceo@gmail.com>',
                   "Are you at your desk? I need a favor from you, keep this between us.")["verdict"]
    assert not verdict["areas"]["wording"]["lowered"] and verdict["level"] != "low", verdict


def test_a_fake_pass_written_by_someone_else_gets_no_discount():
    fake = your_server_says_pass("raffle.example", writer="mx.attacker.example")
    verdict = scan(fake + "From: news@raffle.example", RAFFLE)["verdict"]
    assert not verdict["areas"]["wording"]["lowered"] and verdict["level"] == "high"


def test_no_authentication_results_gets_no_discount():
    verdict = scan("From: news@raffle.example", RAFFLE)["verdict"]
    assert not verdict["areas"]["wording"]["lowered"] and verdict["level"] == "high"


def test_a_look_alike_domain_with_a_real_pass_gets_no_discount():
    verdict = scan(your_server_says_pass("paypa1.example") + "From: service@paypa1.example", RAFFLE)["verdict"]
    assert not verdict["areas"]["wording"]["lowered"]
    assert verdict["level"] == "veryHigh"                  # a fake sender + a lure = the scam story


def test_a_hacked_real_account_linking_elsewhere_gets_no_discount():
    verdict = scan(your_server_says_pass("raffle.example") + "From: news@raffle.example",
                   "Congratulations, you have won the raffle prize! Claim it: https://claim-prize-now.example/")["verdict"]
    assert not verdict["areas"]["wording"]["lowered"] and verdict["level"] == "high"


def test_asking_for_card_details_is_never_lowered():
    verdict = scan(your_server_says_pass("raffle.example") + "From: news@raffle.example",
                   "To receive your order, reply with your credit card number. https://raffle.example/")["verdict"]
    assert not verdict["areas"]["wording"]["lowered"] and verdict["level"] == "high"


def test_a_risky_file_blocks_the_discount():
    result = made_up(sender=[("senderConfirmed", "weak")], wording=[("prizeClaim", "strong")], files=[[ARCHIVE]])
    result["sender"]["reasons"][0]["values"] = {"domain": "raffle.example"}
    verdict = score_email(result)
    assert not verdict["areas"]["wording"]["lowered"]


# ---------- Part 2: a check that crashes never hides a phish ----------

def test_a_crashing_check_is_listed_and_the_rest_still_counts(monkeypatch):
    import sender_risk.score_sender as score_sender

    def broken_check(facts):
        raise RuntimeError("bug in a check")
    monkeypatch.setattr(score_sender, "CHECKS", [broken_check, *score_sender.CHECKS])
    verdict = split_sample("01-simple-phishing.eml")["verdict"]
    assert verdict["level"] == "veryHigh"
    assert "checkFailed" in not_checked(verdict)


# ---------- added 28/11/2026: a message that is only a picture ----------

PICTURE = '<a href="{link}"><img src="https://cdn.{host}/banner.png" width="600" height="260"></a>'


def scan_html(headers: str, html: str) -> dict:
    head = headers.strip("\n") + ("\nTo: dana@northwind.example\nSubject: Document\nMIME-Version: 1.0\n"
                                  "Content-Type: text/html; charset=utf-8\n")
    return split_email((head + "\n" + html).encode())


def test_a_picture_only_message_from_an_unknown_sender_is_a_wording_sign():
    """evade1: the whole message is one picture that links to the attacker's own new domain."""
    result = scan_html(your_server_says_pass("doc-review.example") + "From: notify@doc-review.example",
                       PICTURE.format(link="https://doc-review.example/s/8812", host="doc-review.example"))
    assert "textOnlyInPicture" in {r["code"] for r in result["wording"]["reasons"]}
    assert result["verdict"]["level"] != "low", result["verdict"]


def test_a_picture_newsletter_from_a_well_known_sender_linking_home_stays_low():
    result = scan_html(your_server_says_pass("eventbrite.com") + "From: news@eventbrite.com",
                       PICTURE.format(link="https://www.eventbrite.com/e/1", host="eventbrite.com"))
    assert "textOnlyInPicture" not in {r["code"] for r in result["wording"]["reasons"]}
    assert result["verdict"]["level"] == "low", result["verdict"]


def test_a_real_banks_fraud_alert_with_a_phone_number_is_low():
    """A real fraud alert from the bank's own confirmed domain: "if this wasn't you, call us" is normal there."""
    verdict = scan(your_server_says_pass("isracard.co.il") + "From: alerts@isracard.co.il",
                   "We noticed a charge of 2,340 ILS at ALIEXPRESS.COM on your card ending 4417. If you did not "
                   "make this transaction, call us at 03-636-4400. Details: https://www.isracard.co.il/alerts")["verdict"]
    assert verdict["level"] == "low", verdict


def test_the_same_call_us_text_from_an_unknown_sender_is_high():
    verdict = scan(your_server_says_pass("card-alerts.example") + "From: alerts@card-alerts.example",
                   "We noticed a charge of 2,340 ILS on your card. If you did not make this transaction, call us "
                   "at 03-636-4400.")["verdict"]
    assert verdict["level"] == "high" and "callbackScam" in {r["code"] for r in verdict["topReasons"]}, verdict
