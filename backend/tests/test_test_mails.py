"""THE SCOREBOARD: every email in test-mails/ graded the way a person drags it into the page.
  every good*.eml                  must be LOW         - no false alarm on normal mail
  every bad*.eml and evade*.eml    at least MEDIUM     - except the KNOWN_MISSES below, each with why
  a known miss that starts being caught must come off the list, so the list always tells the truth.
Why (28/11/2026): 39 fresh emails showed the rules had been tuned to the first 45 - 71% of those were High,
but only 29% of the fresh ones. Now no change can quietly make the app worse on any of them.
It uses the tests' tiny fake list of bad sites (conftest.py), so a name on the real list never hides a gap
in the rules themselves.

Uses: ../../test-mails/ (the emails + ABOUT.md), ../email_parsing/split_email.py
"""

from pathlib import Path

import pytest

from email_parsing.split_email import split_email

TEST_MAILS = Path(__file__).parents[2] / "test-mails"
EMAILS = sorted(TEST_MAILS.glob("*.eml"))

# Phishing the app still grades LOW - what it would need (the remote service in CLAUDE.md "Planned").
KNOWN_MISSES = {
    "bad48": "a calendar invite whose link goes to a brand-new neutral domain - needs the domain's age",
    "bad54": "a hijacked reply chain from a look-alike of a partner the app can't know - needs the domain's age",
    "bad60": "a recruiter on Outlook.com, the link inside a PDF to a neutral domain - needs the domain's age",
    "bad41": "a scammer's \"call to cancel\" note inside a REAL PayPal invoice (paypal.com, everything passes) - looks\n"
             "exactly like a real bank's fraud alert, which must stay LOW (grade_rules.NORMAL_FROM_TRUSTED)",
    # The second fresh set (bad63-74), written after the fixes and graded once - its misses, left as they were:
    "bad63": '"Microsoft Teams" as the name - a brand + a PRODUCT word (Teams) isn\'t seen as the brand yet',
    "bad64": '"המוסד לביטוח לאומי" - the Hebrew prefix (לביטוח) hides the brand name "ביטוח לאומי"',
    "bad66": '"Adobe Acrobat Sign" - brand + product word again; echosign isn\'t one of Adobe\'s words',
    "bad67": "an HTML file that jumps away with a meta refresh and NO script - only pages with a script are read",
    "bad71": "a friendly crypto-scam opener, no link, no ask yet - needs a wording kind for investment lures",
}


def grade(path: Path) -> dict:
    return split_email(path.read_bytes())["verdict"]


def test_there_are_test_mails():
    assert len(EMAILS) >= 89, "test-mails/ is missing emails"
    assert set(KNOWN_MISSES) <= {path.stem for path in EMAILS}


@pytest.mark.parametrize("path", [p for p in EMAILS if p.stem.startswith("good")], ids=lambda p: p.stem)
def test_normal_mail_is_low(path):
    verdict = grade(path)
    assert verdict["level"] == "low", (path.stem, verdict["score"], [r["code"] for r in verdict["topReasons"]])


@pytest.mark.parametrize("path", [p for p in EMAILS if not p.stem.startswith("good")], ids=lambda p: p.stem)
def test_phishing_is_at_least_medium(path):
    verdict = grade(path)
    if path.stem in KNOWN_MISSES:
        assert verdict["level"] == "low", f"{path.stem} is caught now - take it off KNOWN_MISSES"
        return
    assert verdict["level"] != "low", (path.stem, verdict["score"], [r["code"] for r in verdict["topReasons"]])
