"""Tests for the activity log: every step of a scan and of the History is recorded - in the
server log (JSON, for CloudWatch) AND in the activity_log table - with no email content,
and the page can report only its fixed list of actions.
Also: one JSON line per web request (with the browser's fingerprint), and a visitor can't fake their address.

Uses the test database (conftest.py). "browser" = a new browser with its own visitor cookie.
"""

import asyncio
import json
import logging
import uuid
from pathlib import Path

import pytest
from fastapi import Request, Response
from fastapi.testclient import TestClient
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from activity_log.action_codes import PAGE_ACTIONS, SERVER_EVENTS, VISITOR_ACTIONS
from activity_log.json_log_format import JsonLogFormatter
from activity_log.log_every_request import MAX_PATH_LETTERS, log_every_request
from activity_log.record_action import log_server_event, record_action, visitor_fingerprint
from activity_log.server_name import SERVER_NAME
from api.activity_route import PageAction
from conftest import sample_bytes
from database.connect import database_connection
from email_parsing.limits import MAX_EMAIL_BYTES
from main import app

pytestmark = pytest.mark.usefixtures("empty_history")


def actions_of(browser) -> list[dict]:
    """This browser's activity, OLDEST first (the page shows it newest first)."""
    return list(reversed(browser.get("/api/activity").json()["actions"]))


def scan(browser, sample="01-simple-phishing.eml"):
    return browser.post("/api/parse", content=sample_bytes(sample), headers={"X-File-Name": "invoice.eml"}).json()


# --- What a scan records -----------------------------------------------------------------------

def test_a_scan_records_uploaded_then_finished(browser):
    fresh = scan(browser)
    uploaded, finished = actions_of(browser)

    assert uploaded["action"] == "emailUploaded"
    assert uploaded["details"] == {"size": len(sample_bytes("01-simple-phishing.eml")), "source": "file"}

    assert finished["action"] == "scanFinished"
    assert finished["emailId"] == fresh["savedId"]
    assert finished["emailName"] == "invoice.eml"
    assert finished["details"]["riskLevel"] == "veryHigh"
    assert finished["details"]["score"] == fresh["verdict"]["score"]
    assert finished["details"]["saved"] is True
    assert finished["details"]["milliseconds"] >= 0


def test_a_pasted_email_is_recorded_as_pasted(browser):
    browser.post("/api/parse", content=b"Dear customer, click here.", headers={"Content-Type": "text/plain"})
    assert actions_of(browser)[0]["details"]["source"] == "paste"


@pytest.mark.parametrize("email, error_code", [
    (b" \n ", "errorEmptyFile"),
    (b"x" * (MAX_EMAIL_BYTES + 1), "errorTooBig"),
])
def test_a_refused_email_records_scan_failed(browser, email, error_code):
    browser.post("/api/parse", content=email)
    (failed,) = actions_of(browser)
    assert failed["action"] == "scanFailed"
    assert failed["details"]["errorCode"] == error_code


def test_an_email_that_breaks_the_reader_records_scan_failed(browser, monkeypatch):
    import api.parse_route as parse_route
    monkeypatch.setattr(parse_route, "split_email", lambda raw: 1 / 0)
    assert browser.post("/api/parse", content=b"Subject: hi\n\nhello").status_code == 422
    uploaded, failed = actions_of(browser)
    assert (uploaded["action"], failed["action"]) == ("emailUploaded", "scanFailed")
    assert failed["details"]["errorCode"] == "errorCannotParse"


# --- What the History records ----------------------------------------------------------------

def test_opening_and_deleting_are_recorded(browser):
    saved_id = scan(browser)["savedId"]
    browser.get(f"/api/history/{saved_id}")
    browser.delete(f"/api/history/{saved_id}")
    scan(browser)
    browser.delete("/api/history")

    codes = [a["action"] for a in actions_of(browser)]
    assert codes == ["emailUploaded", "scanFinished", "savedEmailOpened", "savedEmailDeleted",
                     "emailUploaded", "scanFinished", "historyCleared"]
    assert actions_of(browser)[-1]["details"] == {"count": 1}


def test_a_deleted_email_leaves_its_activity_with_an_empty_link(browser):
    saved_id = scan(browser)["savedId"]
    browser.delete(f"/api/history/{saved_id}")
    finished = next(a for a in actions_of(browser) if a["action"] == "scanFinished")
    assert finished["emailId"] is None and finished["emailName"] is None


# --- What the page may report ----------------------------------------------------------------

def test_the_page_reports_a_risky_exact_copy(browser):
    saved_id = scan(browser)["savedId"]
    reply = browser.post("/api/activity", json={
        "action": "exactLinkCopied", "emailId": saved_id, "linkNumber": 1, "linkLevel": "high"})
    assert reply.status_code == 204
    copied = actions_of(browser)[-1]
    assert copied["action"] == "exactLinkCopied"
    assert copied["emailId"] == saved_id
    assert copied["details"] == {"linkNumber": 1, "linkLevel": "high"}


@pytest.mark.parametrize("report", [
    {"action": "scanFinished", "linkNumber": 1, "linkLevel": "high"},          # a server-only action
    {"action": "anything", "linkNumber": 1, "linkLevel": "high"},              # unknown
    {"action": "exactLinkCopied", "linkNumber": 1, "linkLevel": "low"},        # low links aren't reported
    {"action": "exactLinkCopied", "linkNumber": 0, "linkLevel": "high"},       # no link 0
    {"action": "exactLinkCopied", "linkNumber": 1, "linkLevel": "high", "url": "https://evil.example"},  # no links!
    {"action": "exactLinkCopied", "emailId": "1 OR 1=1", "linkNumber": 1, "linkLevel": "high"},
])
def test_the_page_can_report_nothing_else(browser, report):
    assert browser.post("/api/activity", json=report).status_code == 422
    assert actions_of(browser) == []


def test_someone_elses_email_id_is_dropped_from_a_report(browser):
    saved_id = scan(browser)["savedId"]
    stranger = TestClient(app)
    stranger.post("/api/activity", json={"action": "exactLinkCopied", "emailId": saved_id,
                                         "linkNumber": 1, "linkLevel": "high"})
    (copied,) = actions_of(stranger)
    assert copied["emailId"] is None


def test_the_page_action_model_matches_the_code_list():
    assert set(PageAction.model_fields["action"].annotation.__args__) == PAGE_ACTIONS
    assert PAGE_ACTIONS <= VISITOR_ACTIONS
    assert not VISITOR_ACTIONS & SERVER_EVENTS


# --- Only YOUR activity -----------------------------------------------------------------------

def test_another_browser_sees_none_of_it(browser):
    scan(browser)
    assert TestClient(app).get("/api/activity").json() == {"actions": []}


# --- The rows and the log lines ----------------------------------------------------------------

def test_each_row_says_which_server_did_it(browser):
    scan(browser)
    with database_connection() as connection:
        names = {row["server_name"] for row in connection.execute("SELECT server_name FROM activity_log")}
    assert names == {SERVER_NAME}


def test_log_lines_are_json_with_no_email_content(browser, caplog):
    caplog.set_level(logging.INFO, logger="mail_detector.activity")
    scan(browser)
    lines = [json.loads(JsonLogFormatter().format(record)) for record in caplog.records
             if record.name == "mail_detector.activity"]
    finished = next(line for line in lines if line["action"] == "scanFinished")
    assert finished["server"] == SERVER_NAME
    assert finished["level"] == "INFO" and finished["riskLevel"] == "veryHigh"

    everything = json.dumps(lines)
    for secret in ("paypa1", "PayPal", "Your account is limited", "invoice.eml", "http"):
        assert secret not in everything
    visitor = browser.cookies["visitor"]
    assert visitor not in everything                 # the full ID never appears (it works like a key)…
    assert finished["visitor"] == visitor_fingerprint(visitor)  # …only its short fingerprint


def test_an_unknown_code_is_a_mistake_in_our_code():
    with pytest.raises(ValueError):
        record_action(str(uuid.uuid4()), "somethingNew")
    with pytest.raises(ValueError):
        log_server_event("somethingNew")


def test_recording_never_fails_when_the_database_is_down(database_down, caplog):
    caplog.set_level(logging.INFO, logger="mail_detector.activity")
    record_action(str(uuid.uuid4()), "emailUploaded", size=1, source="file")
    messages = [record.getMessage() for record in caplog.records]
    assert "emailUploaded" in messages and "databaseUnavailable" in messages


# --- One line per request (activity_log/log_every_request.py) ----------------------------------

def request_lines(caplog) -> list[dict]:
    return [json.loads(JsonLogFormatter().format(record)) for record in caplog.records
            if record.name == "mail_detector.requests"]


def test_every_request_is_one_json_line_with_the_browser(browser, caplog):
    caplog.set_level(logging.INFO, logger="mail_detector.requests")
    browser.get("/")      # the first answer gives this browser its cookie…
    caplog.clear()
    browser.get("/")      # …which it sends from now on
    [line] = request_lines(caplog)
    assert line["message"] == "request" and line["method"] == "GET" and line["path"] == "/"
    assert line["status"] == 200 and isinstance(line["milliseconds"], int) and line["ip"] == "testclient"
    assert line["server"] == SERVER_NAME
    visitor = browser.cookies["visitor"]
    assert line["visitor"] == visitor_fingerprint(visitor)  # the same short fingerprint as the activity lines
    assert visitor not in json.dumps(line)                   # never the full ID


def test_a_browser_without_a_cookie_has_no_visitor(caplog):
    caplog.set_level(logging.INFO, logger="mail_detector.requests")
    TestClient(app).get("/")
    [line] = request_lines(caplog)
    assert "visitor" not in line and line["status"] == 200


def test_the_query_is_left_out_and_long_paths_are_cut(caplog):
    caplog.set_level(logging.INFO, logger="mail_detector.requests")
    robot = TestClient(app)
    robot.get("/boaform/admin/formLogin?username=admin&psd=admin")  # a real robot's knock (seen on AWS)
    robot.get("/" + "a" * 500)
    knock, long_one = request_lines(caplog)
    assert knock["path"] == "/boaform/admin/formLogin" and knock["status"] == 404
    assert "psd" not in json.dumps(knock)
    assert len(long_one["path"]) == MAX_PATH_LETTERS


def test_successful_health_checks_stay_out_of_the_log(caplog):
    caplog.set_level(logging.INFO, logger="mail_detector.requests")
    TestClient(app).get("/api/health")
    assert request_lines(caplog) == []


def fake_request(path: str) -> Request:
    return Request({"type": "http", "method": "GET", "path": path, "query_string": b"", "headers": [],
                    "client": ("10.0.1.5", 40000)})


def test_a_failing_health_check_and_a_crash_are_still_written(caplog):
    caplog.set_level(logging.INFO, logger="mail_detector.requests")

    async def answers_503(request):
        return Response(status_code=503)

    async def crashes(request):
        raise RuntimeError("the app broke")

    asyncio.run(log_every_request(fake_request("/api/health"), answers_503))
    with pytest.raises(RuntimeError):
        asyncio.run(log_every_request(fake_request("/api/parse"), crashes))
    failing, crashed = request_lines(caplog)
    assert failing["path"] == "/api/health" and failing["status"] == 503     # a FAILING health check is written
    assert crashed["path"] == "/api/parse" and crashed["status"] == 500 and crashed["ip"] == "10.0.1.5"


def test_the_request_log_is_switched_on():
    assert any(middleware.kwargs.get("dispatch") is log_every_request for middleware in app.user_middleware)


# --- The visitor's address can't be faked ------------------------------------------------------

def address_seen_by_the_app(trusted: str, x_forwarded_for: bytes) -> str:
    """What uvicorn gives the app as the visitor's address, for a request that came from the load balancer."""
    seen = {}

    async def app_that_reads_the_address(scope, receive, send):
        seen["address"] = scope["client"][0]

    middleware = ProxyHeadersMiddleware(app_that_reads_the_address, trusted_hosts=trusted)
    scope = {"type": "http", "client": ("10.0.1.5", 40000), "headers": [(b"x-forwarded-for", x_forwarded_for)]}
    asyncio.run(middleware(scope, None, None))
    return seen["address"]


def test_a_faked_forwarded_address_is_ignored():
    # A robot sends "X-Forwarded-For: 1.2.3.4"; the load balancer ADDS the address it really saw.
    header = b"1.2.3.4, 203.0.113.7"
    assert address_seen_by_the_app("10.0.0.0/16", header) == "203.0.113.7"  # ours on AWS: the real one
    assert address_seen_by_the_app("*", header) == "1.2.3.4"                # the old "*" believed the fake


def test_the_address_cloudfront_saw_is_the_one_believed():
    # browser → CloudFront (adds the address it saw) → the load balancer (adds CloudFront's address) → us.
    header = b"1.2.3.4, 203.0.113.7, 130.176.88.1"     # a fake, the real visitor, CloudFront
    believed = "10.0.0.0/16,130.176.0.0/16"            # our network + CloudFront's addresses (one of them here)
    assert address_seen_by_the_app(believed, header) == "203.0.113.7"        # the real one - never the fake
    assert address_seen_by_the_app("10.0.0.0/16", header) == "130.176.88.1"  # without CloudFront's list: CloudFront


def test_the_box_trusts_forwarded_addresses_only_from_our_network():
    recipe = (Path(__file__).resolve().parents[2] / "Dockerfile").read_text()
    assert '"--forwarded-allow-ips", "*"' not in recipe  # the network comes from FORWARDED_ALLOW_IPS instead
    assert '"--no-access-log"' in recipe                 # uvicorn's plain lines off - ours are JSON
