"""Tests for the content part: which text is chosen, HTML to text, charsets."""

from conftest import split_sample, warning_codes


def test_plain_text_email():
    content = split_sample("01-simple-phishing.eml")["content"]
    assert content["source"] == "text"
    assert content["text"].startswith("Dear customer,")
    assert "http://192.168.4.20/paypal/login" in content["text"]


def test_text_version_wins_over_html():
    content = split_sample("02-text-html-and-pdf.eml")["content"]
    assert content["source"] == "text"
    assert content["text"] == "Hi,\nPlease see the attached invoice."


def test_html_only_becomes_safe_text_with_real_link_targets():
    content = split_sample("03-html-only.eml")["content"]
    assert content["source"] == "html"
    assert "Your password expires today." in content["text"]
    assert "https://www.microsoft.com/reset [http://login.example-security.example/reset]" in content["text"]
    assert "Thanks & regards," in content["text"]
    for hidden in ("alert", "color: red", "Hidden title", "<"):
        assert hidden not in content["text"]


def test_hebrew_windows_1255_quoted_printable():
    assert split_sample("04-hebrew-encoded.eml")["content"]["text"] == "שלום עולם, נא לאמת את החשבון שלך."


def test_sender_lies_about_charset():
    result = split_sample("05-wrong-charset.eml")
    assert result["content"]["text"] == "Café prices ✓ — שלום"
    assert "badCharset" in warning_codes(result)


def test_html_with_inline_image():
    content = split_sample("08-inline-image.eml")["content"]
    assert content == {**content, "source": "html", "text": "See our new collection!"}


def test_text_before_and_after_a_photo_is_kept():
    text = split_sample("11-text-around-a-photo.eml")["content"]["text"]
    assert text == "Part one, before the photo.\n\nPart two, after the photo."


def test_forwarded_email_body_is_not_mixed_in():
    assert split_sample("07-forwarded-email.eml")["content"]["text"] == "FYI, see the email below."


def test_missing_divider_still_shows_text():
    result = split_sample("10-missing-boundary.eml")
    assert "the divider line never appears" in result["content"]["text"]
    assert "brokenStructure" in warning_codes(result)


def test_pasted_body_without_headers():
    result = split_sample("15-body-only-pasted.txt")
    assert "noHeaders" in warning_codes(result)
    assert result["headers"]["main"] == []
    assert result["content"]["text"].startswith("Important: your parcel is waiting.")
