"""Tests for the sender check (backend/sender_risk/ + email_parsing/auth_results.py): every trick must
be caught - AND legitimate senders (sending services, newsletters, people on Gmail, mailing lists,
real replies) must not be called High. False alarms are bugs too.
All addresses are made up (.example), except well-known public services (gmail.com, mailgun.org …)."""

import socket
import time

import pytest

from conftest import split_sample
from email_parsing.auth_results import read_auth_details
from email_parsing.split_email import split_email
from sender_risk.sender_addresses import addresses_in

ZERO_WIDTH_SPACE = chr(0x200B)
RIGHT_TO_LEFT_MARK = chr(0x200F)
ZERO_WIDTH_JOINER = chr(0x200D)


def scan(headers: str, subject: str = "Hello") -> dict:
    head = headers.strip("\n")
    if "\nSubject:" not in "\n" + head:
        head += f"\nSubject: {subject}"
    return split_email((head + "\nContent-Type: text/plain; charset=utf-8\n\nHello").encode())


def sender_of(headers: str, subject: str = "Hello") -> dict:
    return scan(headers, subject)["sender"]


def codes(sender: dict) -> set[str]:
    return {reason["code"] for reason in sender["reasons"]}


def received_by(server: str) -> str:
    return (f"Received: from mail.sender.example (mail.sender.example [203.0.113.9])\n"
            f"        by {server} with ESMTPS id x1; Wed, 25 Nov 2026 10:00:00 +0000\n")


def auth(results: str, server: str = "mx.receiver.example") -> str:
    """Results written by the server that received the email - so they are believed."""
    return received_by(server) + f"Authentication-Results: {server};\n        {results}\n"


# ---------- caught: HIGH ----------

@pytest.mark.parametrize("headers, code", [
    ('From: "PayPal" <service@paypa1.example>', "brandNameWrongAddress"),
    ('From: "PayPal Support" <paypal.help@gmail.com>', "companyNameFromFreeMail"),
    ('From: "Google Security" <google.security.team@gmail.com>', "companyNameFromFreeMail"),
    ('From: "Apple" <apple.id.help@icloud.com>', "companyNameFromFreeMail"),         # Apple's own free mail
    ('From: "support@paypal.com" <x@evil.example>', "nameHasOtherAddress"),
    ('From: "PayPaI Support" <help@secure-mail.example>', "brandNameWrongAddress"),    # capital i, not l
    ('From: "PAYPAL SECURITY" <help@secure-mail.example>', "brandNameWrongAddress"),
    ('From: "Pay Pal" <help@secure-mail.example>', "brandNameWrongAddress"),
    ('From: "PаyPal" <help@secure-mail.example>', "nameMixedAlphabets"),               # Cyrillic а
    ('From: "Mizrahi Bank Support" <alerts@secure-mail.example>', "brandNameWrongAddress"),
    ("From: alerts@paypa1.example", "brandLookAlike"),
    ("From: alerts@pаypal.example", "mixedAlphabets"),                                  # Cyrillic а
    ("From: billing@paypal-verify.example", "brandWithSecurityWord"),
    ('From: "Dana (Northwind)" <dana.northwind@gmail.com>\nTo: ron@northwind.example', "yourCompanyNameFromOutside"),
    ("From: it@n0rthwind.example\nTo: ron@northwind.example", "yourCompanyLookAlike"),
    ("From: ceo@northwind.example\nReply-To: ceo.northwind@gmail.com", "replyToFreeMail"),
    ("From: billing@company.example\nReply-To: billing@cornpany.example", "replyToLookAlike"),
    (auth("spf=fail smtp.mailfrom=x@paypal.com; dkim=none; dmarc=fail header.from=paypal.com")
     + "From: service@paypal.com", "allAuthFailed"),
])
def test_tricks_are_high(headers, code):
    sender = sender_of(headers)
    assert sender["level"] == "high", sender
    assert code in codes(sender), sender


def test_the_phishing_sample_is_high():
    sender = split_sample("01-simple-phishing.eml")["sender"]
    assert sender["level"] == "high"
    assert {"allAuthFailed", "brandNameWrongAddress", "brandLookAlike"} <= codes(sender)


def test_two_medium_signs_make_high():
    sender = sender_of("From: billing@shop.example\nReply-To: pay@other-shop.example", subject="RE: Invoice 4471")
    assert sender["level"] == "high" and {"fakeReply", "replyToOtherDomain"} <= codes(sender)


# ---------- warning signs: MEDIUM ----------

@pytest.mark.parametrize("headers, subject, code", [
    ("From: billing@shop.example\nReply-To: payments@other-shop.example", "Hello", "replyToOtherDomain"),
    ("From: billing@shop.example", "RE: Invoice 4471", "fakeReply"),
    ("From: billing@shop.example", "AW: Rechnung", "fakeReply"),
    ("From: billing@shop.example", "השב: חשבונית", "fakeReply"),
    ('From: "IT Support" <it.support.desk@gmail.com>', "Hello", "teamNameFromFreeMail"),
    (auth("spf=pass smtp.mailfrom=b@shop.example; dkim=none; dmarc=fail header.from=shop.example")
     + "From: news@shop.example", "Hello", "dmarcFail"),
    ("From: billing@shop.example", f"Pass{ZERO_WIDTH_SPACE}word expires", "subjectHiddenCharacters"),
    (f'From: "Pay{ZERO_WIDTH_SPACE}ments" <billing@shop.example>', "Hello", "senderHiddenCharacters"),
    ("From: news@shop.example\nFrom: news@other-shop.example", "Hello", "twoFromHeaders"),
    ("From: undisclosed sender", "Hello", "senderUnreadable"),
    ("From: alice@example.org)<bob@example.com>", "Hello", "senderUnreadable"),   # the CVE-2023-27043 shape
    (auth("dkim=pass header.d=real-shop.example; spf=pass smtp.mailfrom=b@real-shop.example; "
          "dmarc=pass header.from=real-shop.example") + "From: billing@other-shop.example", "Hello", "dmarcOtherDomain"),
])
def test_warning_signs_are_medium(headers, subject, code):
    sender = sender_of(headers, subject)
    assert sender["level"] == "medium", sender
    assert code in codes(sender), sender


# ---------- legitimate senders: must stay LOW ----------

SENDING_SERVICE_EMAIL = """
Received: from m228-4.mailgun.net (m228-4.mailgun.net [159.135.228.4])
        by mx.google.com with ESMTPS id abc123; Wed, 25 Nov 2026 10:00:00 +0000
Authentication-Results: mx.google.com;
       dkim=pass header.i=@northwind.comeet-notifications.com header.s=mx header.b=AbC1;
       dkim=pass header.i=@mailgun.org header.s=mailo header.b=DeF2;
       spf=pass (google.com: domain of bounce+1a2b@comeet-notifications.com designates 159.135.228.4 as permitted sender) smtp.mailfrom="bounce+1a2b@comeet-notifications.com";
       dmarc=pass (p=NONE sp=NONE dis=NONE) header.from=northwind.comeet-notifications.com
Return-Path: <bounce+1a2b@comeet-notifications.com>
From: Northwind <jobs@northwind.comeet-notifications.com>
Reply-To: Northwind Hiring <hiring@northwind.comeet-notifications.com>
"""


@pytest.mark.parametrize("headers, subject", [
    (SENDING_SERVICE_EMAIL + "To: candidate@gmail.com", "Your interview"),
    (SENDING_SERVICE_EMAIL + "To: dana@northwind.example", "Your interview"),     # the company's own employee
    (auth("dkim=pass header.d=shop.example; dkim=pass header.d=amazonses.com; "
          "spf=pass smtp.mailfrom=0100abc@amazonses.com; dmarc=pass header.from=shop.example")
     + "Return-Path: <0100abc@amazonses.com>\nFrom: Shop News <news@shop.example>", "Weekly deals"),
    ("From: dana-dev <notifications@github.com>\nReply-To: Northwind/app <reply+ABC123@reply.github.com>", "[app] PR #12"),
    ("From: Google <no-reply@accounts.google.com>", "Security alert"),
    ('From: "Netflix" <info@mailer.netflix.com>', "New on Netflix"),
    ('From: "Amazon.com" <store-news@amazon.de>', "Deals"),                         # a brand's country ending
    ("From: Dana Mizrahi <dana.mizrahi@gmail.com>", "Lunch?"),                     # a surname that is a bank's name
    ("From: Chase Miller <chase.miller@gmail.com>", "Lunch?"),
    ('From: "The Daily Ledger" <news@dailyledger.example>', "Today's news"),       # "ledger" - a common word
    ('From: "Info" <shop.info@gmail.com>', "Opening hours"),                       # a small shop on Gmail
    ("From: Shop Support <support@shop.example>\nReply-To: support@shop.zendesk.com", "Your ticket"),
    ("From: dana@shop.example\nThread-Index: AQHZ1234abcd", "RE: budget"),         # a real Outlook reply
    ("From: dana@shop.example\nIn-Reply-To: <abc@shop.example>", "Re: lunch"),
    ("From: dana@shop.example", "FW: the report"),                                 # forwards are not judged
    ("From: dana@shop.example", f"שלום{RIGHT_TO_LEFT_MARK} abc"),                  # Hebrew direction mark
    ("From: dana@shop.example", f"Family photos 👨{ZERO_WIDTH_JOINER}👩"),          # emoji joiner
    ("Received: from mail.shop.example (mail.shop.example [203.0.113.9])\n"
     "        by BN0PR04MB1234.namprd04.prod.outlook.com with Microsoft SMTP Server; Wed, 25 Nov 2026 10:00:00 +0000\n"
     "Authentication-Results: spf=pass (sender IP is 203.0.113.9) smtp.mailfrom=shop.example; dkim=pass "
     "(signature was verified) header.d=shop.example;dmarc=pass action=none header.from=shop.example;compauth=pass\n"
     "From: news@shop.example", "Hello"),                                             # Microsoft names no writer
])
def test_legitimate_senders_stay_low(headers, subject):
    sender = sender_of(headers, subject)
    assert sender["level"] == "low", sender


def test_sending_service_is_confirmed_and_named():
    sender = sender_of(SENDING_SERVICE_EMAIL + "To: dana@northwind.example")
    assert {"senderConfirmed", "sentByServiceFor"} <= codes(sender)


def test_a_mailing_list_lowers_but_never_hides_a_failure():
    list_email = (auth("spf=pass smtp.mailfrom=bounces@lists.example; dkim=fail header.d=shop.example; "
                       "dmarc=fail header.from=shop.example") + "List-Id: <dev.lists.example>\nFrom: dana@shop.example")
    sender = sender_of(list_email)
    assert sender["level"] == "medium" and {"dmarcFail", "sentViaMailingList"} <= codes(sender)

    # an attacker adding "List-Id" to an email that failed everything: medium, never low
    faked = (auth("spf=fail smtp.mailfrom=x@paypal.com; dkim=none; dmarc=fail header.from=paypal.com")
             + "List-Id: <fake.list.example>\nFrom: service@paypal.com")
    assert sender_of(faked)["level"] == "medium"


# ---------- can the SPF / DKIM / DMARC results be believed? ----------

def test_fake_pass_below_the_real_result_is_ignored():
    email = (received_by("mx.receiver.example")
             + "Authentication-Results: mx.receiver.example; spf=fail smtp.mailfrom=x@paypal.com; dkim=none; "
               "dmarc=fail header.from=paypal.com\n"
             + "Authentication-Results: mx.receiver.example; spf=pass; dkim=pass header.d=paypal.com; "
               "dmarc=pass header.from=paypal.com\n"
             + "From: service@paypal.com")
    result = scan(email)
    assert result["sender"]["level"] == "high" and "allAuthFailed" in codes(result["sender"])
    assert result["headers"]["auth"]["dmarc"] == "fail"


@pytest.mark.parametrize("received", [received_by("mx.receiver.example"), ""])
def test_pass_written_by_someone_else_is_not_believed(received):
    email = (received + "Authentication-Results: mx.google.com; spf=pass smtp.mailfrom=x@paypal.com; "
             "dkim=pass header.d=paypal.com; dmarc=pass header.from=paypal.com\nFrom: service@paypal.com")
    result = scan(email)
    assert "authUnconfirmed" in codes(result["sender"]) and "senderConfirmed" not in codes(result["sender"])
    assert result["headers"]["auth"] == {"spf": None, "dkim": None, "dmarc": None}   # no green badges


def test_microsoft_results_need_a_microsoft_receiver():
    results = "Authentication-Results: spf=pass smtp.mailfrom=shop.example; dmarc=pass header.from=shop.example\n"
    trusted = received_by("BN0PR04MB1234.namprd04.prod.outlook.com") + results + "From: news@shop.example"
    untrusted = received_by("mx.receiver.example") + results + "From: news@shop.example"
    assert "senderConfirmed" in codes(sender_of(trusted))
    assert "authUnconfirmed" in codes(sender_of(untrusted))


def test_auth_details_are_read():
    head = SENDING_SERVICE_EMAIL.strip("\n").split("\n")
    names_and_values, current = [], None
    for line in head:
        if line.startswith((" ", "\t")):
            current["value"] += " " + line.strip()
        else:
            name, value = line.split(":", 1)
            current = {"name": name, "value": value.strip()}
            names_and_values.append(current)
    details = read_auth_details(names_and_values)
    assert details.trust == "confirmed" and details.writer == "mx.google.com"
    assert details.dkim_domains == ("northwind.comeet-notifications.com", "mailgun.org")
    assert details.spf_domain == "comeet-notifications.com"
    assert details.dmarc_domain == "northwind.comeet-notifications.com"


# ---------- reading addresses safely ----------

def test_encoded_comma_in_a_name_is_one_address():
    found = addresses_in(["=?UTF-8?B?U21pdGgsIEpvaG4=?= <john@shop.example>"])   # "Smith, John"
    assert [(a.name, a.address) for a in found] == [("Smith, John", "john@shop.example")]


def test_address_shapes():
    assert [a.domain for a in addresses_in(["Team: a@one.example, b@two.example;"])] == ["one.example", "two.example"]
    assert addresses_in(["a@one.example"])[0].domain == "one.example"
    quoted = addresses_in(['"support@paypal.com" <x@evil.example>'])[0]
    assert (quoted.name, quoted.address) == ("support@paypal.com", "x@evil.example")
    assert addresses_in(["x@דוגמה.ישראל"])[0].domain.startswith("xn--")
    assert addresses_in(["<<<>>>"])[0].domain == ""
    assert addresses_in(["<>"]) == []


# ---------- worst cases ----------

def test_never_uses_the_internet(monkeypatch):
    def no_internet(*args, **kwargs):
        raise AssertionError("tried to use the internet")
    monkeypatch.setattr(socket, "create_connection", no_internet)
    monkeypatch.setattr(socket.socket, "connect", no_internet)
    monkeypatch.setattr(socket, "getaddrinfo", no_internet)
    assert sender_of('From: "PayPal" <service@paypa1.example>')["level"] == "high"


def test_thousands_of_received_lines_and_a_giant_name_are_fast():
    received = received_by("mx.receiver.example") * 5000
    giant_name = "Pay Pal " * 130_000
    started = time.monotonic()
    sender = sender_of(received + f'From: "{giant_name}" <x@evil.example>\nReply-To: ' + "a@b.example, " * 5000)
    assert time.monotonic() - started < 5
    assert sender["level"] in ("low", "medium", "high")


def test_a_crashing_check_does_not_break_the_scan(monkeypatch):
    import sender_risk.score_sender as score_sender

    def broken_check(facts):
        raise RuntimeError("bug in a check")
    monkeypatch.setattr(score_sender, "CHECKS", [broken_check, *score_sender.CHECKS])
    assert sender_of('From: "PayPal" <service@paypa1.example>')["level"] == "high"


def test_pasted_text_has_no_sender():
    assert split_email(b"Dear customer, click www.parcel-fee-example.com")["sender"] is None


def test_domain_reasons_say_they_are_about_the_senders_domain():
    reasons = sender_of("From: alerts@paypa1.example")["reasons"]
    look_alike = next(reason for reason in reasons if reason["code"] == "brandLookAlike")
    assert look_alike["about"] == "senderDomain"
    assert all("about" not in reason for reason in reasons if reason["code"] != "brandLookAlike")


@pytest.mark.parametrize("subject, prefix", [("RE: Invoice", "RE:"), ("AW: Rechnung", "AW:"), ("Re [2]: x", "Re [2]:"),
                                             ("השב: חשבונית", "השב:")])
def test_fake_reply_names_the_prefix_it_found(subject, prefix):
    reason = next(r for r in sender_of("From: billing@shop.example", subject)["reasons"] if r["code"] == "fakeReply")
    assert reason["values"]["prefix"] == prefix


# ---------- added 28/11/2026: brands' full sender names (mostly Hebrew), services that send for a person ----------

@pytest.mark.parametrize("headers", [
    'From: "משטרת ישראל - אגף התנועה" <no-reply@traffic-notice.example>',     # bad51 (+ any words around it)
    'From: "ישראכרט" <service@alerts.example>',
    'From: "מכבי שירותי בריאות" <info@update.example>',
    'From: "חילן - מערכת שכר" <noreply@payslip.example>',
])
def test_a_brands_hebrew_name_from_another_address_is_high(headers):
    sender = sender_of(headers)
    assert sender["level"] == "high" and "brandNameWrongAddress" in codes(sender), sender


@pytest.mark.parametrize("headers", [
    'From: "בנק לאומי" <noreply@leumi.co.il>',               # the brand's own domain
    'From: "Dana Levi" <dana@shop.example>',
    'From: "מכבי" <coach@sport.example>',                    # "Maccabi" alone (a sports club, a name) - not the HMO
])
def test_the_real_brand_and_people_stay_low(headers):
    assert sender_of(headers)["level"] == "low", sender_of(headers)


def test_a_fake_government_sender_domain_is_high():
    sender = sender_of('From: "Notice" <no-reply@police-gov-il.example>')
    assert "fakeGovernmentSite" in codes(sender) and sender["level"] == "high", sender


def test_a_service_sending_for_a_person_with_replies_to_them_is_normal():
    """ "Shira Golan via DocuSign" <dse@docusign.net>, Reply-To: Shira (good8) - only a weak note."""
    sender = sender_of('From: "Shira Golan via DocuSign" <dse_na4@docusign.net>\n'
                       'Reply-To: Shira Golan <shira.golan@partner.example>')
    assert sender["level"] == "low" and "replyToPersonViaService" in codes(sender), sender
    other = sender_of('From: "Billing" <billing@docusign.net>\nReply-To: <collect@partner.example>')
    assert "replyToOtherDomain" in codes(other), other          # no "via": still a medium sign
