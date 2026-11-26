"""Tests for the server itself: POST /api/parse, size limit, errors, health check, the page."""

import random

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
