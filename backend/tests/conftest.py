"""Shared helpers for the tests: load a sample email, split it, and a test client for the API.

The tests use their OWN database (mail_detector_test, made by dev/start-database.sh) -
never the real History. It is set here, before the server code is loaded.
Like on AWS, the setup (tables + the app user) runs first with the main user, and then the app runs
as the LIMITED user (mail_detector_app) - so every History test also proves its 3 rights are enough.
The list of known bad sites is a TINY FAKE one (FAKE_BAD_NAMES, example domains only), made here before any
test - never the real ~11 MB list, so the results never depend on the day of the last refresh.
"""

import os
import shutil
import tempfile

from psycopg.conninfo import make_conninfo

SETUP_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "postgresql://localhost:5432/mail_detector_test")
APP_USER = "mail_detector_app"
os.environ["DATABASE_URL"] = make_conninfo(SETUP_DATABASE_URL, user=APP_USER)  # the app = the limited user

FAKE_LIST_FOLDER = tempfile.mkdtemp(prefix="mail-detector-test-list-")
os.environ["DOMAIN_LIST_FILE"] = os.path.join(FAKE_LIST_FOLDER, "bad-domains.txt")   # → the fake list below

from pathlib import Path  # noqa: E402 - after DATABASE_URL on purpose

import psycopg  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import database.connect as connect  # noqa: E402
from database.connect import database_connection  # noqa: E402
from database.setup_database import setup_database  # noqa: E402
from domain_lists.build_domain_list import make_list, write_list_file  # noqa: E402
from email_parsing.split_email import split_email  # noqa: E402
from main import app  # noqa: E402

SAMPLES_DIR = Path(__file__).parent / "sample_emails"

# The fake list of known bad sites (+ a few "well-known" ranks), made the same way as the real one.
FAKE_LIST_DATE = "2026-11-27"
FAKE_BAD_NAMES = {"phish-login.example", "secure.account-check.example", "example-phish.github.io",
                  "smallshop.example", "my-page.freebuilder.example", "my-blog.midhost.example",
                  "malware-files.test", "192.0.2.10",
                  "deep.phish-login.example",        # KEEP ONE: phish-login.example covers it
                  "pay.smallshop.example",           # kept: under a softer site
                  # real sites that the safety filter must leave out:
                  "bigsite.example", "www.bigsite.example", "sites.google.com", "counter.busy-cdn.example"}
FAKE_RANKS = {"google.com": 1, "bigsite.example": 50, "github.io": 128, "freebuilder.example": 375,
              "smallshop.example": 250_000, "midhost.example": 300_000}       # Tranco
FAKE_BUSY_HOSTS = {"counter.busy-cdn.example": 500}   # Umbrella: a busy real hostname
write_list_file(make_list(FAKE_BAD_NAMES, FAKE_RANKS, FAKE_BUSY_HOSTS), FAKE_LIST_DATE, "TEST",
                Path(os.environ["DOMAIN_LIST_FILE"]))


def sample_bytes(name: str) -> bytes:
    return (SAMPLES_DIR / name).read_bytes()


def split_sample(name: str) -> dict:
    return split_email(sample_bytes(name))


def main_header(result: dict, name: str) -> str | None:
    return next((h["value"] for h in result["headers"]["main"] if h["name"] == name), None)


def warning_codes(result: dict) -> set[str]:
    return {w["code"] for w in result["warnings"]}


@pytest.fixture(scope="session", autouse=True)
def fake_domain_list():
    """The fake list's folder is removed after the last test."""
    yield Path(os.environ["DOMAIN_LIST_FILE"])
    shutil.rmtree(FAKE_LIST_FOLDER, ignore_errors=True)


@pytest.fixture(scope="session", autouse=True)
def database_set_up():
    """Before any test: the tables + the app user, as the main user - like an AWS server at start."""
    with psycopg.connect(SETUP_DATABASE_URL) as connection:
        setup_database(connection, APP_USER)


@pytest.fixture
def setup_connection():
    """A connection as the database's MAIN user (for tests that look at the setup itself)."""
    with psycopg.connect(SETUP_DATABASE_URL) as connection:
        yield connection


@pytest.fixture(scope="session")
def client():
    return TestClient(app)


@pytest.fixture
def browser():
    """A NEW browser: no cookie yet, so it gets its own visitor ID (its own History)."""
    return TestClient(app)


@pytest.fixture
def empty_history():
    """Both History tables emptied before the test (DELETE - the app user may not TRUNCATE)."""
    with database_connection() as connection:
        connection.execute("DELETE FROM activity_log")
        connection.execute("DELETE FROM saved_emails")


class BrokenPool:
    """Stands in for the connection pool when the database is "down"."""
    def connection(self, timeout=None):
        from psycopg_pool import PoolTimeout
        raise PoolTimeout("the database is down (test)")


@pytest.fixture
def database_down(monkeypatch):
    """The database can't be reached during this test (and works again after it)."""
    monkeypatch.setattr(connect, "_get_pool", lambda: BrokenPool())
    monkeypatch.setattr(connect, "_failed_at", None)
    yield
    connect._failed_at = None
