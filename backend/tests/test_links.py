"""Tests for finding links (backend/link_finding/): every place they hide, every disguise."""

import socket
import time

import pytest

from conftest import sample_bytes, split_sample, warning_codes
from email_parsing.limits import MAX_LINKS
from email_parsing.split_email import split_email
from link_finding.browser_ipv4 import read_browser_ipv4
from link_finding.find_links_in_text import find_links_in_text
from link_finding.real_address import read_real_address


def links_of(sample: str) -> dict:
    """real address → link"""
    return {link["realUrl"]: link for link in split_sample(sample)["links"]}


def places(link: dict) -> set:
    return {place["where"] for place in link["foundIn"]}


# ---------- where a link REALLY goes (browser rules) ----------

@pytest.mark.parametrize("written, real_url, notes", [
    ("http://google.com@evil.example/x", "http://evil.example/x", {"atSign"}),
    ("http://evil.example\\@google.com/", "http://evil.example/@google.com/", {"disguisedHost"}),
    ("http://3232235777/", "http://192.168.1.1/", {"ipAddress", "ipTrick"}),
    ("http://0xC0A80101/x", "http://192.168.1.1/x", {"ipAddress", "ipTrick"}),
    ("http://0300.0250.0001.0001/", "http://192.168.1.1/", {"ipAddress", "ipTrick"}),
    ("http://%65vil.example/", "http://evil.example/", {"disguisedHost"}),
    ("http://ｅｖｉｌ．ｅｘａｍｐｌｅ/", "http://evil.example/", {"disguisedHost"}),
    ("https://пример.рф/вход", "https://xn--e1afmkfd.xn--p1ai/вход", {"otherAlphabet"}),
    ("https://аpple.com/id", "https://xn--pple-43d.com/id", {"otherAlphabet"}),
    ("http://[2001:db8::1]:8080/login", "http://[2001:db8::1]:8080/login", {"ipAddress", "ipv6"}),
    ("paypal-secure.com/login", "http://paypal-secure.com/login", {"noScheme"}),
    ("//pr.example/x", "https://pr.example/x", set()),
    ("HTTPS://Evil.Example:443/A", "https://evil.example/A", set()),
    ("  https://spaces.example/a\n", "https://spaces.example/a", set()),
    ("https://pay​pal.example/", "https://paypal.example/", {"hiddenCharacters"}),
    ("mailto:boss@evil.example", "mailto:boss@evil.example", {"email"}),
    ("javascript:alert(1)", "javascript:alert(1)", {"javascript"}),
])
def test_real_address(written, real_url, notes):
    real = read_real_address(written)
    assert real.url == real_url
    assert real.notes == notes


@pytest.mark.parametrize("host, ip", [
    ("3232235777", "192.168.1.1"), ("0xC0A80101", "192.168.1.1"), ("192.168.257", "192.168.1.1"),
    ("0300.0250.0001.0001", "192.168.1.1"), ("1.2.3.4", "1.2.3.4"),
    ("evil.com", None), ("1.2.3.4.5", None), ("256.1.1.1", None), ("example.123x", None),
])
def test_browser_ipv4(host, ip):
    assert read_browser_ipv4(host) == ip


# ---------- links in text ----------

def test_links_in_text_every_way_of_writing():
    links = links_of("16-links-in-text.eml")
    expected = {
        "https://secure-login.example/verify?id=1": set(),                # final "." removed
        "http://login-verify-account-example.com/login": {"noScheme"},
        "http://www.bank-example.co.il": {"noScheme"},
        "http://10.20.30.40/admin": {"ipAddress", "noScheme"},
        "http://192.168.1.1/admin": {"ipAddress", "ipTrick"},
        "http://[2001:db8::1]:8080/login": {"ipAddress", "ipv6"},
        "http://xn--e1afmkfd.xn--p1ai/вход": {"noScheme", "otherAlphabet"},
        "https://xn--6dbbec0c.xn--4dbrk0ce/כניסה": {"otherAlphabet"},     # Hebrew
        "https://xn--pple-43d.com/id": {"otherAlphabet"},                  # Cyrillic "а"
        "http://at-trick.example/x": {"atSign"},
        "http://backslash-trick.example/@google.com/": {"disguisedHost"},
        "https://defanged-site.example/payload": {"defanged"},
        "http://paypal-login-example.com/verify": {"hiddenCharacters", "noScheme"},
        "https://en.wikipedia.org/wiki/Foo_(bar)": set(),                 # brackets kept, ")." removed
        "https://long-link.example/a/very/long/path": set(),              # joined over two lines
        "mailto:support@mailto-target.example": {"email"},
        "http://invoice.zip": {"noScheme"},                                # .zip is a real web ending
    }
    for real_url, notes in expected.items():
        assert real_url in links, real_url
        assert set(links[real_url]["notes"]) == notes, real_url


def test_things_that_are_not_links():
    urls = " ".join(links_of("16-links-in-text.eml"))
    assert "report.pdf" not in urls             # no ".pdf" web ending
    assert "not-a-link.example" not in urls     # an email address
    assert "hxxp" not in urls and "[.]" not in urls
    assert "https://long-link.example/a/very/" not in links_of("16-links-in-text.eml")  # no half link


def test_links_keep_reading_order():
    found = [link for link, _notes in find_links_in_text("b.example.com then https://a.example/ then c.example.org")]
    assert found == ["b.example.com", "https://a.example/", "c.example.org"]


# ---------- links in HTML ----------

def test_links_in_html_every_hiding_place():
    links = links_of("17-links-in-html.eml")
    expected = {
        "https://auto-redirect.example/": "htmlRedirect",
        "https://css-in-style-tag.example/i.png": "htmlStyle",
        "https://css-in-attribute.example/bg.png": "htmlStyle",
        "https://real-target.example/login": "htmlLink",
        "https://base-site.example/folder/relative/page.html": "htmlLink",   # made full by <base>
        "https://protocol-relative.example/x": "htmlLink",
        "https://in-javascript.example/x": "htmlLink",
        "https://inside-data-link.example/post": "htmlLink",
        "https://form-target.example/collect": "htmlForm",
        "https://image-src.example/pixel.gif": "htmlImage",
        "https://srcset-two.example/b.png": "htmlImage",
        "https://iframe-src.example/embed": "htmlFrame",
        "https://in-srcdoc.example/": "htmlFrame",
        "https://in-script.example/steal": "htmlScript",
        "https://in-onclick.example/": "htmlScript",
        "https://in-data-attribute.example/": "htmlOther",
        "https://outlook-only-button.example/": "htmlComment",
        "http://www.visible-text-example.com": "text",
        "https://entity-coded.example/": "text",
        "https://spaces-around.example/": "htmlLink",
        "tel:+1-555-0100": "htmlLink",
    }
    for real_url, where in expected.items():
        assert real_url in links, real_url
        assert where in places(links[real_url]), real_url


def test_link_text_that_shows_another_site():
    link = links_of("17-links-in-html.eml")["https://real-target.example/login"]
    assert link["linkTexts"] == ["https://www.mybank-example.com/login"]
    assert "textShowsOtherSite" in {reason["code"] for reason in link["risk"]["reasons"]}
    assert link["risk"]["level"] == "high"


def test_links_hidden_in_javascript_and_data_links():
    links = links_of("17-links-in-html.eml")
    assert links["https://in-javascript.example/x"]["insideOf"].startswith("javascript:")
    assert links["https://inside-data-link.example/post"]["insideOf"].startswith("data:text/html")
    data_link = next(link for url, link in links.items() if url.startswith("data:"))
    assert {"dataLink", "wrapper"} <= set(data_link["notes"])


def test_anchors_and_inline_images_are_not_links():
    urls = " ".join(links_of("17-links-in-html.eml"))
    assert "#top" not in urls and "cid:" not in urls


# ---------- tracking pixels ----------

@pytest.mark.parametrize("real_url, is_pixel", [
    ("https://open-tracker.example/o/abc123", True),    # width="1" height="1"
    ("https://hidden-tracker.example/p.gif", True),     # style="display:none"
    ("https://css-tracker.example/p.gif", True),        # style="width:1px; height:1px"
    ("https://banner.example/banner.png", False),       # a normal 600 × 200 picture
    ("https://logo.example/logo.png", False),           # no size given
])
def test_tracking_pixels_are_noted(real_url, is_pixel):
    link = links_of("20-tracking-pixels.eml")[real_url]
    assert ("trackingPixel" in link["notes"]) == is_pixel
    assert places(link) == {"htmlImage"}


@pytest.mark.parametrize("attributes, expected", [
    ({"width": "1", "height": "1"}, True), ({"width": "3px", "height": "2"}, True), ({"width": "0"}, True),
    ({"style": "visibility: hidden"}, True), ({"style": "opacity:0;"}, True),
    ({"style": "max-width:1px; max-height:1px"}, False), ({"width": "1"}, False),
    ({"width": "600", "height": "1"}, False), ({}, False), ({"style": "opacity: 0.5"}, False),
])
def test_tracking_pixel_rule(attributes, expected):
    from link_finding.tracking_pixel import is_tracking_pixel
    assert is_tracking_pixel(attributes) is expected


# ---------- links hidden inside links ----------

@pytest.mark.parametrize("hidden", [
    "https://hidden-one.example/login",      # Outlook Safe Links
    "https://hidden-two.example/path",       # Proofpoint v2
    "https://hidden-three.example/a",        # Proofpoint v3
    "https://hidden-four.example/",          # Google redirect
    "https://hidden-five.example/",          # base64
    "https://hidden-six.example/x",          # in the path
    "https://hidden-seven.example/",         # wrapped twice
])
def test_unwrapping(hidden):
    links = links_of("18-wrapped-links.eml")
    assert hidden in links
    assert "hiddenInside" in links[hidden]["notes"]
    assert links[hidden]["insideOf"]


def test_no_junk_copies_from_unwrapping():
    hidden_three = [url for url in links_of("18-wrapped-links.eml") if url.startswith("https://hidden-three.example")]
    assert hidden_three == ["https://hidden-three.example/a"]


# ---------- links in headers and attachments ----------

def test_links_in_headers():
    links = links_of("19-links-in-attachments.eml")
    assert links["https://unsubscribe.example/u?id=1"]["foundIn"][0] == {"where": "header", "inFile": None, "detail": "List-Unsubscribe"}
    assert links["https://in-a-header.example/c"]["foundIn"][0]["detail"] == "X-Campaign-Url"
    assert "mailto:unsubscribe@list.example" in links


@pytest.mark.parametrize("real_url, in_file", [
    ("https://attached-html-form.example/post", "login.html"),
    ("https://html-with-generic-type.example/", "page.htm"),          # HTML sent as "octet-stream"
    ("http://www.attached-text-example.com", "notes.txt"),
    ("https://svg-link.example/", "logo.svg"),
    ("https://calendar-link.example/meet", "invite.ics"),
    ("https://inner-unsubscribe.example/u", "forwarded.eml"),
    ("https://inside-attached-email.example/reset", "forwarded.eml"),
    ("https://two-levels-down.example/", "forwarded.eml › deeper.eml"),
])
def test_links_in_attachments(real_url, in_file):
    links = links_of("19-links-in-attachments.eml")
    assert real_url in links
    assert links[real_url]["foundIn"][0]["inFile"] == in_file


def test_pdf_links_are_found_and_svg_format_labels_are_not():
    links = links_of("19-links-in-attachments.eml")
    pdf_link = links["https://inside-a-pdf.example/"]   # read by ../file_risk/pdf_file.py
    assert pdf_link["foundIn"][0]["where"] == "fileLink" and pdf_link["foundIn"][0]["inFile"].endswith(".pdf")
    assert "w3.org" not in " ".join(links)       # xmlns="http://www.w3.org/2000/svg" is not a link


def test_pasted_text_without_headers_has_links():
    result = split_email(b"Dear customer, pay here: parcel-fee-example.com/pay")
    assert [link["realUrl"] for link in result["links"]] == ["http://parcel-fee-example.com/pay"]


def test_same_link_in_text_and_html_is_one_link_with_two_places():
    link = links_of("02-text-html-and-pdf.eml")["http://evil.example/invoice"]
    assert places(link) == {"htmlLink"}


# ---------- worst cases ----------

def test_never_uses_the_internet(monkeypatch):
    def no_internet(*args, **kwargs):
        raise AssertionError("tried to use the internet")
    monkeypatch.setattr(socket, "create_connection", no_internet)
    monkeypatch.setattr(socket.socket, "connect", no_internet)
    monkeypatch.setattr(socket, "getaddrinfo", no_internet)
    for sample in ("16-links-in-text.eml", "17-links-in-html.eml", "18-wrapped-links.eml", "19-links-in-attachments.eml"):
        split_sample(sample)


def test_too_many_links():
    text = " ".join(f"https://site{n}.example/" for n in range(MAX_LINKS + 500))
    result = split_email(b"From: a@example.com\n\n" + text.encode())
    assert len(result["links"]) == MAX_LINKS
    assert "tooManyLinks" in warning_codes(result)


@pytest.mark.parametrize("junk", [
    "a." * 500_000,                              # 1 MB of dots (URLExtract alone takes 3.5 s on this)
    ".com" * 200_000,                            # makes URLExtract throw its "too many" error
    "http://" * 100_000,                         # schemes with nothing after them
    "x" * 1_000_000,                             # one huge word
    ("www.example.com/" * 50 + " ") * 2_000,     # very many long links
])
def test_junk_text_is_fast(junk):
    started = time.monotonic()
    split_email(b"From: a@example.com\n\n" + junk.encode())
    assert time.monotonic() - started < 8


def test_redirect_loop_stops():
    loop = "https://loop.example/?u=https%3A%2F%2Floop.example%2F%3Fu%3Dhttps%253A%252F%252Floop.example%252F"
    result = split_email(b"From: a@example.com\n\n" + loop.encode())
    assert 1 <= len(result["links"]) <= 10


def test_data_link_inside_data_link_stops():
    import base64
    page = "<a href='https://bottom.example/'>x</a>"
    for _ in range(20):
        page = f"<a href='data:text/html;base64,{base64.b64encode(page.encode()).decode()}'>x</a>"
    email = b"From: a@example.com\nContent-Type: text/html\n\n" + page.encode()
    result = split_email(email)
    assert len(result["links"]) <= 25


# ---------- added 28/11/2026 ----------

def test_links_inside_an_rtf_attachment_are_found():
    """evade8: the pay link hid inside an RTF file."""
    rtf = (r'{\rtf1\ansi Invoice 88231\par {\field{\*\fldinst HYPERLINK "https://pay.example/invoice/88231"}'
           r'{\fldrslt Pay invoice}}\par }')
    email = ("From: a@example.com\nSubject: Invoice\nMIME-Version: 1.0\n"
             'Content-Type: multipart/mixed; boundary="b"\n\n--b\nContent-Type: text/plain\n\nSee attached.\n'
             '--b\nContent-Type: application/rtf; name="Invoice.rtf"\nContent-Disposition: attachment; '
             'filename="Invoice.rtf"\n\n' + rtf + "\n--b--\n")
    urls = [link["url"] for link in split_email(email.encode())["links"]]
    assert any("pay.example/invoice/88231" in url for url in urls), urls
