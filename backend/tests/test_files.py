"""Tests for the files part: names, types, sizes, inline files, attached emails."""

from conftest import split_sample, warning_codes


def names(result: dict) -> list[str]:
    return [f["name"] for f in result["files"]]


def test_pdf_attachment():
    files = split_sample("02-text-html-and-pdf.eml")["files"]
    assert len(files) == 1
    assert files[0]["name"] == "invoice.pdf"
    assert files[0]["contentType"] == "application/pdf"
    assert files[0]["size"] == 77
    assert files[0]["inline"] is False


def test_tricky_file_names():
    assert names(split_sample("06-tricky-filenames.eml")) == [
        "חשבונית.pdf",              # filename*=utf-8''%D7%97...
        "דוח.xlsx",                  # filename="=?UTF-8?B?...?="
        "passwd",                    # "../../etc/passwd" - path removed
        "evil.exe",                  # "C:\Windows\Temp\evil.exe" - path removed
        "attachment-5.bin",          # no name at all
        "invoice[U+202E]fdp.exe",    # hidden "flip text" character made visible
    ]


def test_forwarded_email_is_one_file_with_its_subject():
    files = split_sample("07-forwarded-email.eml")["files"]
    assert names({"files": files}) == ["suspicious.eml"]   # payload.zip inside it is NOT listed
    assert files[0]["isEmail"] is True
    assert files[0]["emailSubject"] == "Reset your password now"


def test_inline_logo_is_marked_inline():
    files = split_sample("08-inline-image.eml")["files"]
    assert files[0]["name"] == "logo.png"
    assert files[0]["inline"] is True


def test_broken_base64_does_not_crash():
    result = split_sample("09-broken-base64.eml")
    assert names(result) == ["broken.pdf"]
    assert "brokenStructure" in warning_codes(result)


def test_calendar_invite_without_name_is_a_file():
    assert names(split_sample("13-calendar-invite.eml")) == ["attachment-1.ics"]


def test_no_files():
    assert split_sample("01-simple-phishing.eml")["files"] == []
