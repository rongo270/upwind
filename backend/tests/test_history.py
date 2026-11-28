"""Tests for the email History: every scan is saved, listed, opened again and deleted -
only by the browser that scanned it - and the database being down never breaks a scan.

Uses the test database (conftest.py). "browser" = a new browser with its own visitor cookie.
"""

import uuid

import pytest
from fastapi.testclient import TestClient

from conftest import sample_bytes
from database.delete_old_rows import delete_old_rows
from database.safe_text import safe_json_value, safe_text
from email_parsing import limits
from email_history import save_email
from main import app

pytestmark = pytest.mark.usefixtures("empty_history")


def scan(browser, sample="01-simple-phishing.eml", file_name="01-simple-phishing.eml"):
    headers = {"X-File-Name": file_name} if file_name else {"Content-Type": "text/plain; charset=utf-8"}
    reply = browser.post("/api/parse", content=sample_bytes(sample), headers=headers)
    assert reply.status_code == 200
    return reply.json()


# --- The visitor cookie -------------------------------------------------------------------------

def test_a_new_browser_gets_a_safe_random_cookie(browser):
    reply = browser.get("/")
    cookie = reply.headers["set-cookie"]
    assert cookie.startswith("visitor=")
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie
    assert uuid.UUID(browser.cookies["visitor"]).version == 4


def test_the_same_browser_keeps_its_id(browser):
    browser.get("/")
    first = browser.cookies["visitor"]
    browser.get("/api/history")
    assert browser.cookies["visitor"] == first


def test_a_made_up_cookie_is_replaced():
    browser = TestClient(app, cookies={"visitor": "'; DROP TABLE saved_emails; --"})
    reply = browser.get("/api/history")
    assert reply.json() == {"emails": []}
    new_id = reply.headers["set-cookie"].split(";")[0].removeprefix("visitor=")
    assert uuid.UUID(new_id).version == 4


def test_the_health_check_gets_no_cookie(browser):
    assert "set-cookie" not in browser.get("/api/health").headers


def test_the_cookie_is_secure_behind_https(browser):
    reply = browser.get("/api/history", headers={"X-Forwarded-Proto": "https"})
    assert "Secure" in reply.headers["set-cookie"]


def test_the_cookie_is_secure_behind_cloudfront(browser):
    # On AWS the load balancer only saw CloudFront's plain http - CloudFront's own note says the browser used https.
    reply = browser.get("/api/history", headers={"X-Forwarded-Proto": "http", "CloudFront-Forwarded-Proto": "https"})
    assert "Secure" in reply.headers["set-cookie"]


def test_the_cookie_is_not_secure_on_plain_http(browser):
    assert "Secure" not in browser.get("/api/history").headers["set-cookie"]  # the Mac: http://localhost


# --- Saving and listing -------------------------------------------------------------------------

def test_every_scan_is_saved_and_listed_newest_first(browser):
    first = scan(browser, "01-simple-phishing.eml", "first.eml")
    second = scan(browser, "22-normal-attachments.eml", "second.eml")
    emails = browser.get("/api/history").json()["emails"]
    assert [e["id"] for e in emails] == [second["savedId"], first["savedId"]]

    newest = emails[0]
    assert newest["fileName"] == "second.eml"
    assert newest["level"] == second["verdict"]["level"]
    assert newest["score"] == second["verdict"]["score"]
    assert newest["canOpen"] is True


def test_the_list_line_has_sender_and_subject(browser):
    scan(browser)
    saved = browser.get("/api/history").json()["emails"][0]
    assert saved["sender"] == '"PayPal Support" <support@paypa1-secure.example>'
    assert saved["subject"] == "Your account is limited"


def test_a_pasted_email_has_no_file_name(browser):
    scan(browser, "15-body-only-pasted.txt", file_name=None)
    saved = browser.get("/api/history").json()["emails"][0]
    assert saved["fileName"] is None
    assert saved["subject"] == ""


def test_a_file_name_with_hebrew_and_folders_is_cleaned(browser):
    scan(browser, file_name="C%3A%5Cmail%5C%D7%97%D7%A9%D7%91%D7%95%D7%A0%D7%99%D7%AA.eml")  # C:\mail\חשבונית.eml
    assert browser.get("/api/history").json()["emails"][0]["fileName"] == "חשבונית.eml"


def test_a_saved_email_opens_exactly_as_it_was(browser):
    fresh = scan(browser)
    opened = browser.get(f"/api/history/{fresh['savedId']}").json()
    assert opened["fileName"] == "01-simple-phishing.eml"
    assert opened["result"] == {key: value for key, value in fresh.items() if key != "savedId"}


def test_long_texts_are_cut_for_the_list(browser):
    email = b"From: a@example.com\nSubject: " + b"x" * 5000 + b"\n\nHello"
    browser.post("/api/parse", content=email)
    saved = browser.get("/api/history").json()["emails"][0]
    assert len(saved["subject"]) == limits.MAX_SAVED_TEXT_CHARS


def test_a_result_too_big_to_keep_saves_only_its_line(browser, monkeypatch):
    monkeypatch.setattr(save_email, "MAX_SAVED_RESULT_BYTES", 100)
    fresh = scan(browser)
    saved = browser.get("/api/history").json()["emails"][0]
    assert saved["canOpen"] is False
    assert browser.get(f"/api/history/{fresh['savedId']}").status_code == 404


def test_garbage_and_nothing_characters_are_saved_safely(browser):
    reply = browser.post("/api/parse", content=b"Subject: a\x00b\n\nhello \x00 world \xff\xfe")
    assert reply.status_code == 200
    assert reply.json()["savedId"] is not None


def test_text_postgres_refuses_becomes_a_broken_letter():
    assert safe_text("a\x00b\ud800c") == "a\ufffdb\ufffdc"
    assert safe_json_value({"k\x00": ["x\x00", 1, None, {"y": "\udfff"}]}) == {"k\ufffd": ["x\ufffd", 1, None, {"y": "\ufffd"}]}


# --- Only YOUR emails -------------------------------------------------------------------------

def test_another_browser_sees_nothing(browser):
    fresh = scan(browser)
    stranger = TestClient(app)
    assert stranger.get("/api/history").json() == {"emails": []}
    assert stranger.get(f"/api/history/{fresh['savedId']}").status_code == 404
    assert stranger.delete(f"/api/history/{fresh['savedId']}").status_code == 404
    assert stranger.delete("/api/history").json() == {"deleted": 0}
    assert len(browser.get("/api/history").json()["emails"]) == 1  # still there


def test_someone_elses_id_looks_exactly_like_a_missing_one(browser):
    fresh = scan(browser)
    stranger = TestClient(app)
    theirs = stranger.get(f"/api/history/{fresh['savedId']}")
    missing = stranger.get(f"/api/history/{uuid.uuid4()}")
    assert theirs.status_code == missing.status_code == 404
    assert theirs.json() == missing.json() == {"errorKey": "savedEmailNotFound"}


def test_a_bad_id_is_refused(browser):
    assert browser.get("/api/history/not-an-id").status_code == 422
    assert browser.delete("/api/history/1 OR 1=1").status_code == 422


# --- Deleting -----------------------------------------------------------------------------------

def test_delete_one(browser):
    keep = scan(browser)
    gone = scan(browser)
    assert browser.delete(f"/api/history/{gone['savedId']}").json() == {"deleted": 1}
    assert [e["id"] for e in browser.get("/api/history").json()["emails"]] == [keep["savedId"]]
    assert browser.get(f"/api/history/{gone['savedId']}").status_code == 404


def test_delete_all(browser):
    scan(browser)
    scan(browser)
    assert browser.delete("/api/history").json() == {"deleted": 2}
    assert browser.get("/api/history").json() == {"emails": []}


def test_emails_older_than_60_days_are_deleted(browser, setup_connection):
    old = scan(browser)
    new = scan(browser)
    # Make one email "old" - as the MAIN user: the app's user may not change rows (no UPDATE right).
    setup_connection.execute(
        "UPDATE saved_emails SET scanned_at = now() - make_interval(days => %s) WHERE id = %s",
        (limits.KEEP_DAYS + 1, old["savedId"]),
    )
    setup_connection.execute("UPDATE activity_log SET happened_at = now() - interval '61 days' WHERE email_id = %s",
                             (old["savedId"],))
    setup_connection.commit()
    deleted = delete_old_rows()
    assert deleted["emails"] == 1 and deleted["actions"] >= 1
    assert [e["id"] for e in browser.get("/api/history").json()["emails"]] == [new["savedId"]]


# --- When the database is down ----------------------------------------------------------------

def test_a_scan_still_works_when_the_database_is_down(browser, database_down):
    reply = browser.post("/api/parse", content=sample_bytes("01-simple-phishing.eml"))
    assert reply.status_code == 200
    body = reply.json()
    assert body["savedId"] is None
    assert body["verdict"]["level"] == "veryHigh"


def test_history_says_unavailable_when_the_database_is_down(browser, database_down):
    for reply in (browser.get("/api/history"), browser.get(f"/api/history/{uuid.uuid4()}"),
                  browser.delete("/api/history"), browser.get("/api/activity")):
        assert reply.status_code == 503
        assert reply.json() == {"errorKey": "historyUnavailable"}


def test_the_health_check_does_not_depend_on_the_database(browser, database_down):
    assert browser.get("/api/health").json() == {"status": "ok"}
