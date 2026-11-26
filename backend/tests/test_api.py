"""Tests for the server itself: POST /api/parse, size limit, errors, health check, the page, X-Served-By."""

import random

from activity_log.server_name import SERVER_NAME
from api.served_by_header import header_safe_name
from conftest import sample_bytes
from email_parsing.limits import MAX_EMAIL_BYTES


def test_parse_a_file(client):
    reply = client.post("/api/parse", content=sample_bytes("02-text-html-and-pdf.eml"))
    assert reply.status_code == 200
    body = reply.json()
    assert set(body) == {"headers", "sender", "content", "wording", "files", "links", "readerView", "warnings", "verdict",
                         "savedId"}
    assert body["files"][0]["name"] == "invoice.pdf"
    assert body["links"][0]["realUrl"] == "http://evil.example/invoice"


def test_parse_pasted_text(client):
    reply = client.post("/api/parse", content="Dear customer, click here.".encode(),
                        headers={"Content-Type": "text/plain; charset=utf-8"})
    assert reply.status_code == 200
    assert reply.json()["content"]["text"] == "Dear customer, click here."


def test_empty_email(client):
    reply = client.post("/api/parse", content=b"  \n ")
    assert reply.status_code == 422
    assert reply.json() == {"errorKey": "errorEmptyFile"}


def test_too_big_email(client):
    reply = client.post("/api/parse", content=b"x" * (MAX_EMAIL_BYTES + 1))
    assert reply.status_code == 413
    assert reply.json() == {"errorKey": "errorTooBig"}


def test_garbage_never_crashes_the_server(client):
    rng = random.Random(7)
    for _ in range(15):
        garbage = bytes(rng.randrange(256) for _ in range(rng.randrange(1, 3000)))
        assert client.post("/api/parse", content=garbage).status_code in (200, 422)


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_page_is_served(client):
    reply = client.get("/")
    assert reply.status_code == 200
    assert "<title>Mail Detector</title>" in reply.text


def test_every_answer_says_which_server_answered(client):
    # The API, the page, and even an error - the load balancer's visitors can always see who answered.
    for reply in (client.get("/api/health"), client.get("/"), client.post("/api/parse", content=b"")):
        assert reply.headers["X-Served-By"] == header_safe_name(SERVER_NAME)


def test_served_by_name_can_never_break_a_header():
    assert header_safe_name("i-0d13f2a9b8c7e6d54") == "i-0d13f2a9b8c7e6d54"
    assert header_safe_name("ip-10-0-11-23.eu-north-1.compute.internal") == "ip-10-0-11-23.eu-north-1.compute.internal"
    assert header_safe_name("evil\r\nSet-Cookie: visitor=x") == "evilSet-Cookievisitorx"
    assert header_safe_name("שרת") == "unknown"
    assert len(header_safe_name("a" * 500)) == 64
