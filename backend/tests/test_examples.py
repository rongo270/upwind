"""The "Try an example" emails (frontend/examples/): the list matches the files, every title exists in English AND
Hebrew, the server hands them out, and each one gets the grade it is there to show - 15 phishing at least High,
5 normal ones Low. If a rule change flips one, this fails before a reviewer sees it.
(Graded with the tests' tiny fake list of bad sites - the rules alone must catch them.)

Uses: ../../frontend/examples/ (example-emails.js + emails/), ../cli/page_texts.py (texts.js), ../email_parsing/split_email.py
"""

import re
from pathlib import Path

import pytest

from cli.page_texts import page_texts
from email_parsing.split_email import split_email

EXAMPLES = Path(__file__).resolve().parents[2] / "frontend" / "examples"
LIST_FILE = EXAMPLES / "example-emails.js"
EMAILS = EXAMPLES / "emails"

# What each example is there to show (the list itself doesn't say - the visitor finds out by scanning).
NORMAL = {"amazon-shipped.eml", "leumi-statement.eml", "microsoft-sign-in-alert.eml", "supplier-invoice.eml",
          "israel-post-parcel.eml"}
TAG_KEYS = ["tryExample", "examplesTitle", "examplesNote", "exampleEnglish", "exampleHebrew", "exampleWithFile",
            "exampleLoadFailed", "chosenFileReady", "removeFile"]


def listed_examples() -> list[dict]:
    lines = re.findall(r'\{ file: "([^"]+)", titleKey: "(\w+)", language: "(en|he)", hasFile: (true|false) \}',
                       LIST_FILE.read_text())
    return [{"file": f, "titleKey": k, "language": lang, "hasFile": has == "true"} for f, k, lang, has in lines]


def test_the_list_and_the_files_match():
    listed = [example["file"] for example in listed_examples()]
    assert len(listed) == 20 and len(set(listed)) == 20
    assert sorted(listed) == sorted(path.name for path in EMAILS.glob("*.eml"))
    assert len(NORMAL) == 5 and NORMAL <= set(listed)


def test_every_title_and_label_is_in_both_languages():
    keys = [example["titleKey"] for example in listed_examples()] + TAG_KEYS
    for language in ("en", "he"):
        texts = page_texts(language)
        assert [key for key in keys if key not in texts] == [], language


def test_the_file_names_dont_give_the_answer_away():
    for example in listed_examples():
        assert not re.search(r"bad|good|phish|fake|scam|evade", example["file"]), example["file"]


@pytest.mark.parametrize("example", listed_examples(), ids=lambda e: e["file"])
def test_each_example_shows_what_it_is_there_for(example):
    raw = (EMAILS / example["file"]).read_bytes()
    result = split_email(raw)
    level = result["verdict"]["level"]
    if example["file"] in NORMAL:
        assert level == "low", (example["file"], result["verdict"]["score"])
    else:
        assert level in ("high", "veryHigh"), (example["file"], level, result["verdict"]["score"])
    assert bool(result["files"]) == example["hasFile"], example["file"]  # the 📎 tag tells the truth


def test_the_server_hands_out_the_examples(client):
    reply = client.get("/examples/emails/kvish6-trip.eml")
    assert reply.status_code == 200 and reply.content == (EMAILS / "kvish6-trip.eml").read_bytes()
    page = client.get("/").text
    assert 'id="examples-button"' in page and 'id="examples-window"' in page and 'id="chosen-file"' in page
