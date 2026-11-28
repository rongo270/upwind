"""Tests for link risk (backend/link_risk/): every trick must be caught - AND every legitimate
look-alike must stay Low (false alarms are bugs too)."""

import random
import socket
import string
import time

import pytest

from email_parsing.split_email import split_email
from risk_common.file_name_risk import file_name_findings
from risk_common.letters_apart import letters_apart
from risk_common.look_alike_letters import skeleton
from risk_common.owner_domain import owner_parts


def risk_of(url: str, text: str = "click", to: str = "customer@example.com") -> dict:
    """Puts one link in a small HTML email and returns that link's risk."""
    email = f"From: a@example.com\nTo: {to}\nContent-Type: text/html; charset=utf-8\n\n<a href=\"{url}\">{text}</a>"
    return split_email(email.encode())["links"][0]["risk"]


def codes(risk: dict) -> set[str]:
    return {reason["code"] for reason in risk["reasons"]}


# ---------- caught: HIGH ----------

@pytest.mark.parametrize("url, code", [
    ("https://paypa1.com", "brandLookAlike"),                         # 1 → l
    ("https://pаypal.com/signin", "mixedAlphabets"),                  # Cyrillic "а"
    ("https://rnicrosoft.com", "brandLookAlike"),                     # rn → m
    ("https://pay-pal.com", "brandLookAlike"),                        # hyphen put in
    ("https://paypal.co", "brandWrongEnding"),
    ("https://paypall.com", "brandTypo"),                             # 1 letter added
    ("https://paypla.com", "brandTypo"),                              # 2 letters swapped
    ("https://paypal-verify.com", "brandWithSecurityWord"),
    ("https://paypal-secure-login.com", "brandWithSecurityWord"),
    ("https://evil.example/files/invoice.pdf.exe", "doubleExtension"),
    ("https://evil.example/files/invoice.pdf%252Eexe", "doubleExtension"),   # dot hidden twice
    ("https://evil.example/invoice.exe.", "programFile"),                     # Windows drops the end dot
    ("https://evil.example/disk.iso", "diskImageFile"),                       # strong since 28/11/2026
    ("https://police-gov-il.online/doch", "fakeGovernmentSite"),              # pretends to be gov.il (bad51)
    ("https://gov-il-rishui.info/pay", "fakeGovernmentSite"),
    ("https://taxes.gov.il.refund.top/", "fakeGovernmentSite"),
    ("https://evil.example/setup.exe", "programFile"),
    ("https://evil.example/download?file=report.pdf.js", "doubleExtension"),  # in a parameter
    ("http://3232235777/", "ipDisguised"),
    ("http://0xC0A80101/x", "ipDisguised"),
    ("http://paypal.com@evil.example/", "fakeSiteBeforeAt"),
    ("https://аррӏе.com", "wholeNameLookAlike"),                      # all Cyrillic, looks like "apple"
    ("https://pay​pal-login.example/", "hiddenCharacters"),
    ("http://%65vil.example/", "disguisedName"),
    ("javascript:alert(document.cookie)", "javascriptLink"),
])
def test_tricks_are_high(url, code):
    risk = risk_of(url)
    assert risk["level"] == "high", risk
    assert code in codes(risk), risk


def test_two_medium_signs_make_high():
    risk = risk_of("http://paypal.com.secure-login.xyz/verify")
    assert risk["level"] == "high"
    assert {"brandInName", "loginOnHttp", "riskyEnding"} <= codes(risk)


def test_link_text_shows_another_site():
    risk = risk_of("https://real-target.example/login", text="https://www.mybank-example.com/login")
    assert risk["level"] == "high" and "textShowsOtherSite" in codes(risk)


def test_look_alike_of_the_recipients_own_company():
    risk = risk_of("https://upw1nd.io/login", to="ron@upwind.io")
    assert risk["level"] == "high" and "yourCompanyLookAlike" in codes(risk)


def test_wrapper_takes_the_risk_of_the_link_it_hides():
    safe_links = "https://nam02.safelinks.protection.outlook.com/?url=https%3A%2F%2Fpaypa1.com%2Flogin"
    email = f"From: a@example.com\nContent-Type: text/html\n\n<a href=\"{safe_links}\">Sign in</a>".encode()
    links = split_email(email)["links"]
    wrapper = next(link for link in links if "safelinks" in link["realUrl"])
    hidden = next(link for link in links if link["realUrl"].startswith("https://paypa1.com"))
    assert hidden["risk"]["level"] == "high"
    assert wrapper["risk"]["level"] == "high"
    assert wrapper["risk"]["reasons"][0]["code"] == "hidesRiskyLink"
    assert wrapper["risk"]["reasons"][0]["values"]["number"] == str(links.index(hidden) + 1)


# ---------- warning signs: MEDIUM ----------

@pytest.mark.parametrize("url, code", [
    ("https://paypal-fees-calculator.com", "brandInName"),
    ("https://evil.example/paypal/login", "brandInPath"),
    ("https://bit.ly/3xYz", "shortener"),
    ("https://evil-user.github.io/page", "freeHosting"),
    ("https://site.example:8443/", "unusualPort"),
    ("https://evil.example/photos.zip", "archiveFile"),
    ("https://evil.example/report.docm", "riskyFile"),
    ("https://185.12.3.4/page", "ipAddress"),
    ("http://user@site.example/", "atSign"),
    ("http://shop.example/my-account", "loginOnHttp"),
])
def test_warning_signs_are_medium(url, code):
    risk = risk_of(url)
    assert risk["level"] == "medium", risk
    assert code in codes(risk), risk


# ---------- legitimate links: must stay LOW ----------

@pytest.mark.parametrize("url, text, to", [
    ("https://www.paypal.com/signin", "click", None),
    ("https://paypal.com/x", "www.paypal.com", None),           # www shown, same owner
    ("https://accounts.google.com/signin", "click", None),      # a brand's own subdomain
    ("https://www.google.co.il/search", "click", None),         # a brand's country ending
    ("https://apply.com", "click", None),                       # 1 letter from "apple" - short brand
    ("https://pineapple.com", "click", None),                   # "apple" inside another word
    ("https://groups.google.com/forum", "click", None),         # "ups" inside another word
    ("https://upstairs-furniture.com", "click", None),
    ("https://paperchase.co.uk", "click", None),                # "chase" inside another word
    ("https://דוגמה.ישראל/כניסה", "click", None),               # a real Hebrew site
    ("https://пример.рф", "click", None),                       # a real Russian site
    ("https://example.com/report.pdf", "click", None),
    ("https://example.com/go/example.org", "click", None),      # ends in ".org" - a site, not a program
    ("https://us1.list-manage.com/track/click?u=1", "www.shop-example.com", None),  # Mailchimp
    ("https://www.upwind.io/careers", "click", "ron@upwind.io"),  # your company's REAL site
    ("https://www.linkedin.com/in/someone", "click", None),
    ("mailto:support@example.com", "click", None),
])
def test_legitimate_links_stay_low(url, text, to):
    risk = risk_of(url, text=text, to=to or "customer@example.com")
    assert risk["level"] == "low", risk


# ---------- Israeli brands (brands.json): look-alikes caught, the real sites - and their neighbours - LOW ----------

@pytest.mark.parametrize("url, code", [
    ("https://discountbank.co", "brandWrongEnding"),
    ("https://bezeq-login.com", "brandWithSecurityWord"),
    ("https://shufersa1.co.il", "brandLookAlike"),          # 1 → l
    ("https://e1al.com/booking", "brandLookAlike"),
    ("https://kvish6.com/pay", "brandWrongEnding"),        # the toll-road SMS trick
])
def test_israeli_look_alikes_are_high(url, code):
    risk = risk_of(url)
    assert risk["level"] == "high", risk
    assert code in codes(risk), risk


@pytest.mark.parametrize("url", [
    "https://www.max.co.il", "https://www.cal-online.co.il", "https://www.btl.gov.il", "https://www.taxes.gov.il",
    "https://www.americanexpress.co.il", "https://www.americanexpress.co.in",     # Amex's country sites
    # real sites that a careless brand word would flag (measured on the Tranco top 1 million):
    "https://www.clalbit.co.il", "https://www.leumi.co.il", "https://www.max.com",
    "https://www.t-mobile.com", "https://www.paubox.com", "https://www.cellcom.com",
])
def test_real_israeli_sites_and_their_neighbours_stay_low(url):
    assert risk_of(url)["level"] == "low", url


def test_pictures_and_scripts_are_not_downloads():
    email = ("From: a@example.com\nContent-Type: text/html\n\n"
             '<img src="https://cdn.example/jquery.min.js"><img src="https://cdn.example/app.exe">').encode()
    assert {link["risk"]["level"] for link in split_email(email)["links"]} == {"low"}


def test_safe_links_around_a_safe_link_stays_low():
    url = "https://nam02.safelinks.protection.outlook.com/?url=https%3A%2F%2Fwww.paypal.com%2F"
    email = f"From: a@example.com\nContent-Type: text/html\n\n<a href=\"{url}\">PayPal</a>".encode()
    assert {link["risk"]["level"] for link in split_email(email)["links"]} == {"low"}


def levels_of(url: str) -> list[str]:
    """Every link found for one written link: the link itself first, then the links hidden inside it."""
    email = f"From: a@example.com\nContent-Type: text/html\n\n<a href=\"{url}\">click</a>".encode()
    return [link["risk"]["level"] for link in split_email(email)["links"]]


# A newsletter tracker / safe-link service with the REAL brand site hidden in its path: the brand is the
# hidden link's own site, not "a brand named on another site". (Tracking codes are made up.)
@pytest.mark.parametrize("url", [
    "https://abc123.r.eu-west-1.awstrack.me/L0/https:%2F%2Fchromewebstore.google.com%2Fdetail%2Fsome-extension"
    "%2Fabcdefghijklmnop%3Futm_source=news%26utm_medium=email/1/0102abcd-1234-5678-000000/AbCdEf123=473",
    "https://abc123.r.us-east-1.awstrack.me/L0/https:%2F%2Fwww.apple.com%2Fshop/1/0102abcd-000000/AbCdEf=1",
    "https://abc123.r.us-east-1.awstrack.me/L0/https:%2F%2Fwww.paypal.com%2Fsignin/1/0102abcd-000000/AbCdEf=1",
    "https://abc123.r.us-east-1.awstrack.me/L0/https:%2F%2Fwww.microsoft.com%2Fen-us/1/0102abcd-000000/AbCdEf=1",
    "https://abc123.r.us-east-1.awstrack.me/L0/https:%252F%252Fwww.paypal.com%252Fsignin/1/0102abcd-000000/A=1",  # coded twice
    "https://urldefense.com/v3/__https://www.paypal.com/signin__;!!AbCdEf123!xyz$",                                  # Proofpoint
])
def test_tracker_hiding_a_real_brand_site_stays_low(url):
    assert levels_of(url) == ["low", "low"]


@pytest.mark.parametrize("url, level", [
    # a tracker hiding a FAKE site: the hidden link is judged by itself and passes its risk up
    ("https://abc123.r.us-east-1.awstrack.me/L0/https:%2F%2Fpaypa1-login.example%2Fsignin/1/0102abcd/A=1", "high"),
    ("https://abc123.r.us-east-1.awstrack.me/L0/https:%2F%2Fevil-shop.example%2Fpaypal%2Flogin/1/0102abcd/A=1", "medium"),
    # NOT a known tracker: the site shows its OWN page - PayPal's address pasted in its path is still a sign
    ("https://evil-shop.example/https://www.paypal.com/signin", "medium"),
    ("https://evil-shop.example/paypal/login/https://www.google.com/", "medium"),
])
def test_a_brand_hidden_behind_a_link_is_never_missed(url, level):
    assert levels_of(url)[0] == level


def test_tracking_pixel_is_a_note_not_a_risk():
    from conftest import split_sample
    pixel = next(link for link in split_sample("20-tracking-pixels.eml")["links"] if "open-tracker" in link["realUrl"])
    assert pixel["risk"]["level"] == "low" and "trackingPixel" in codes(pixel["risk"])


# ---------- the building blocks ----------

@pytest.mark.parametrize("first, second, apart", [
    ("paypal", "paypal", 0), ("paypall", "paypal", 1), ("paypla", "paypal", 1),
    ("paypaal1", "paypal", 2), ("microsoft", "google", 3), ("a" * 60, "b" * 60, 3),
])
def test_letters_apart(first, second, apart):
    assert letters_apart(first, second) == apart


@pytest.mark.parametrize("look_alike, real", [
    ("paypa1", "paypal"), ("pаypal", "paypal"), ("rnicrosoft", "microsoft"), ("g00gle", "google"),
    ("аррӏе", "apple"), ("faceb00k", "facebook"), ("n3tflix", "netflix"),
])
def test_look_alike_letters(look_alike, real):
    assert skeleton(look_alike) == skeleton(real)


@pytest.mark.parametrize("host, owner, ending", [
    ("login.paypal.com", "paypal.com", "com"), ("shop.co.uk", "shop.co.uk", "co.uk"),
    ("evil.github.io", "evil.github.io", "github.io"), ("www.google.co.il", "google.co.il", "co.il"),
])
def test_owner_domain(host, owner, ending):
    parts = owner_parts(host)
    assert (parts.owner, parts.ending) == (owner, ending)


def test_owner_domain_of_an_ip_is_none():
    assert owner_parts("192.168.1.1") is None and owner_parts("[2001:db8::1]") is None


@pytest.mark.parametrize("name, code", [
    ("invoice.pdf.exe", "doubleExtension"), ("INVOICE.PDF.EXE", "doubleExtension"),
    ("setup.exe", "programFile"), ("invoice.pdf                .exe", "doubleExtension"),
    ("invoice.exe. . ", "programFile"), ("photo.jpg.iso", "doubleExtension"), ("macros.docm", "riskyFile"),
    ("backup.tar.gz", "archiveFile"), ("report.pdf", None), ("readme", None), ("paypal.com", None),
])
def test_file_names(name, code):
    found = file_name_findings(name)
    assert (found[0]["code"] if found else None) == code


# ---------- worst cases ----------

def test_never_uses_the_internet(monkeypatch):
    def no_internet(*args, **kwargs):
        raise AssertionError("tried to use the internet")
    monkeypatch.setattr(socket, "create_connection", no_internet)
    monkeypatch.setattr(socket.socket, "connect", no_internet)
    monkeypatch.setattr(socket, "getaddrinfo", no_internet)
    assert risk_of("https://paypa1-secure-login.xyz/invoice.pdf.exe")["level"] == "high"


def test_a_thousand_different_strange_domains_is_fast():
    rng = random.Random(3)
    letters = string.ascii_lowercase + "-"
    names = ["".join(rng.choice(letters) for _ in range(rng.randrange(5, 40))).strip("-") or "x" for _ in range(1000)]
    text = " ".join(f"https://{name}.paypal-{name}.xyz/{name}.pdf.exe" for name in names)
    started = time.monotonic()
    result = split_email(b"From: a@example.com\n\n" + text.encode())
    assert time.monotonic() - started < 8
    assert all("risk" in link for link in result["links"])


def test_a_crashing_check_does_not_break_the_scan(monkeypatch):
    import link_risk.score_links as score_links

    def broken_check(link, context):
        raise RuntimeError("bug in a check")
    monkeypatch.setattr(score_links, "CHECKS", [broken_check, *score_links.CHECKS])
    assert risk_of("https://paypa1.com")["level"] == "high"


# ---------- added 28/11/2026: what the fresh test emails (test-mails/bad46-62, evade1-14) slipped past ----------

@pytest.mark.parametrize("url, site", [
    ("https://www.google.com/amp/s/sharedocs-viewer.net/doc/88124", "sharedocs-viewer.net"),     # bad49
    ("https://www.bing.com/ck/a?!&&p=4d1f&ptn=3&u=a1aHR0cHM6Ly9ldmlsLmV4YW1wbGUvbG9naW4&ntb=1", "evil.example"),
])
def test_a_search_engine_redirect_to_another_site_is_medium(url, site):
    risk = risk_of(url)
    assert risk["level"] == "medium" and "redirectToOtherSite" in codes(risk), risk
    assert next(r for r in risk["reasons"] if r["code"] == "redirectToOtherSite")["values"]["site"] == site


@pytest.mark.parametrize("url", [
    "https://www.google.com/url?q=https://example.com/page",     # Google's own notifications use /url?q=
    "https://www.google.com/maps/place/Haifa",
    "https://www.bing.com/search?q=orvanta",
])
def test_other_google_and_bing_links_are_not_redirect_signs(url):
    assert "redirectToOtherSite" not in codes(risk_of(url))


@pytest.mark.parametrize("url", [
    "https://police.gov.il/", "https://www.gov.il/he/departments", "https://taxes.gov.il/refund",
    "https://www.governor.com/", "https://gov-ilan.example/", "https://www.clalbit.co.il",
])
def test_real_government_sites_and_lookalike_words_are_not_fake_government(url):
    assert "fakeGovernmentSite" not in codes(risk_of(url))


def test_your_company_on_a_well_known_site_is_your_own_page():
    """github.com/orvanta/… is the recipient's company's own project (good1) - but on an unknown site it counts."""
    to = "dana@orvanta.co.il"
    assert "brandInPath" not in codes(risk_of("https://github.com/orvanta/route-planner/pull/214", to=to))
    assert "brandInPath" in codes(risk_of("https://evil.example/orvanta/login", to=to))


def test_one_brands_own_site_is_never_another_brands_lookalike():
    """leumi.co.il is Bank Leumi's - not "1 letter off Leumit" (a brand added on 28/11/2026)."""
    assert risk_of("https://www.leumi.co.il/he/digital-documents")["level"] == "low"
    assert risk_of("https://www.leumit.co.il/")["level"] == "low"
    assert risk_of("https://leumit-update.example/")["level"] != "low"      # a real Leumit look-alike still counts
