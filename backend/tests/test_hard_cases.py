"""Worst-case emails: built to break the reader. None of them may crash it or take long."""

import random
import time

import pytest

from conftest import SAMPLES_DIR, sample_bytes, warning_codes
from email_parsing.limits import MAX_BODY_CHARS, MAX_HEADERS, MAX_PARTS
from email_parsing.split_email import EmailTooComplexError, split_email


def test_windows_line_endings():
    crlf = sample_bytes("02-text-html-and-pdf.eml").replace(b"\n", b"\r\n")
    result = split_email(crlf)
    assert result["content"]["text"] == "Hi,\nPlease see the attached invoice."
    assert result["files"][0]["name"] == "invoice.pdf"


def test_bom_and_empty_lines_at_the_start():
    result = split_email(b"\xef\xbb\xbf\n\n  \n" + sample_bytes("01-simple-phishing.eml"))
    assert result["headers"]["main"][0]["name"] == "From"


def test_headers_only_no_body():
    result = split_email(b"From: a@example.com\nSubject: nothing else\n")
    assert result["content"]["source"] == "none"
    assert result["files"] == []


def test_very_long_body_is_cut():
    result = split_email(b"From: a@example.com\n\n" + b"x" * (MAX_BODY_CHARS + 5000))
    assert result["content"]["isCut"] is True
    assert len(result["content"]["text"]) == MAX_BODY_CHARS


def test_too_many_headers():
    headers = b"".join(b"X-Junk-%d: value\n" % n for n in range(MAX_HEADERS + 100))
    result = split_email(b"From: a@example.com\n" + headers + b"\nbody")
    assert len(result["headers"]["all"]) == MAX_HEADERS
    assert "tooManyHeaders" in warning_codes(result)


def test_thousands_of_parts():
    parts = b"".join(
        b"--B\nContent-Type: application/octet-stream\nContent-Disposition: attachment\n\nx\n"
        for _ in range(MAX_PARTS * 4)
    )
    email = b'From: a@example.com\nContent-Type: multipart/mixed; boundary="B"\n\n' + parts + b"--B--\n"
    started = time.monotonic()
    result = split_email(email)
    assert time.monotonic() - started < 5
    assert len(result["files"]) < MAX_PARTS
    assert "tooManyParts" in warning_codes(result)


@pytest.mark.parametrize("levels", [50, 3000])
def test_parts_nested_very_deep(levels):
    """Parts inside parts inside parts… must give a warning or a clear error - never a crash."""
    opening = b"".join(
        b'--L%d\nContent-Type: multipart/mixed; boundary="L%d"\n\n' % (n, n + 1) for n in range(levels)
    )
    closing = b"".join(b"--L%d--\n" % n for n in reversed(range(levels + 1)))
    email = (b'From: a@example.com\nContent-Type: multipart/mixed; boundary="L0"\n\n'
             + opening + b"--L%d\nContent-Type: text/plain\n\ndeep text\n" % levels + closing)
    try:
        result = split_email(email)
        assert "tooDeep" in warning_codes(result)
    except EmailTooComplexError:
        pass  # also fine: the API turns this into a clear "too complex" message


def test_giant_header_parameter_is_fast():
    """Old Python versions were very slow on headers like this (thousands of ; and quotes)."""
    evil = b'Content-Type: text/plain; ' + b'a="b;' * 30_000 + b'"\n'
    started = time.monotonic()
    split_email(b"From: a@example.com\n" + evil + b"\nbody")
    assert time.monotonic() - started < 5


def test_random_garbage_bytes():
    rng = random.Random(1)
    for _ in range(20):
        split_email(bytes(rng.randrange(256) for _ in range(rng.randrange(1, 5000))))


@pytest.mark.parametrize("sample", sorted(p.name for p in SAMPLES_DIR.iterdir()))
def test_damaged_copies_of_every_sample(sample):
    """Cut, scramble and repeat pieces of each sample - the reader must always cope."""
    original = sample_bytes(sample)
    rng = random.Random(sample)
    for _ in range(40):
        damaged = bytearray(original)
        for _ in range(rng.randrange(1, 12)):
            if not damaged:
                damaged = bytearray(b"x")
            spot = rng.randrange(len(damaged))
            action = rng.choice(["flip", "cut", "repeat", "delete"])
            if action == "flip":
                damaged[spot] = rng.randrange(256)
            elif action == "cut":
                del damaged[spot:]
            elif action == "repeat":
                damaged[spot:spot] = damaged[spot:spot + rng.randrange(1, 200)]
            else:
                del damaged[spot:spot + rng.randrange(1, 50)]
        split_email(bytes(damaged))
