"""Tests for the headers part: main headers, all headers, SPF/DKIM/DMARC, decoding."""

from conftest import main_header, split_sample, warning_codes


def test_main_headers_and_auth_results():
    result = split_sample("01-simple-phishing.eml")
    assert main_header(result, "From") == '"PayPal Support" <support@paypa1-secure.example>'
    assert main_header(result, "Subject") == "Your account is limited"
    assert result["headers"]["auth"] == {"spf": "fail", "dkim": "none", "dmarc": "fail"}


def test_all_headers_keep_their_order():
    names = [h["name"] for h in split_sample("01-simple-phishing.eml")["headers"]["all"]]
    assert names[:3] == ["From", "To", "Subject"]


def test_reply_to_on_another_domain_is_shown():
    result = split_sample("02-text-html-and-pdf.eml")
    assert main_header(result, "Reply-To") == "payments@other-domain.example"


def test_spf_from_received_spf_when_no_authentication_results():
    assert split_sample("02-text-html-and-pdf.eml")["headers"]["auth"]["spf"] == "pass"


def test_hebrew_encoded_words_are_decoded():
    result = split_sample("04-hebrew-encoded.eml")
    assert main_header(result, "Subject") == "בדיקת פישינג"
    assert main_header(result, "From") == "הבנק שלך <alerts@your-bank-secure.example>"


def test_unknown_charset_in_header_still_readable():
    result = split_sample("05-wrong-charset.eml")
    assert main_header(result, "Subject") == "Hello there"
    assert "badCharset" in warning_codes(result)


def test_raw_utf8_header_without_encoding():
    assert main_header(split_sample("14-raw-8bit-header.eml"), "Subject") == "שלום raw header"


def test_mailbox_marker_line_is_skipped():
    assert main_header(split_sample("12-mbox-from-line.eml"), "Subject") == "Saved from a mailbox file"
