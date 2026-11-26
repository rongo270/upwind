"""Shared helpers for the tests: load a sample email, split it, and a test client for the API.

The tests use their OWN database (mail_detector_test, made by dev/start-database.sh) -
never the real History. It is set here, before the server code is loaded.
Like on AWS, the setup (tables + the app user) runs first with the main user, and then the app runs
as the LIMITED user (mail_detector_app) - so every History test also proves its 3 rights are enough.
"""

import os

from psycopg.conninfo import make_conninfo

SETUP_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "postgresql://localhost:5432/mail_detector_test")
APP_USER = "mail_detector_app"
os.environ["DATABASE_URL"] = make_conninfo(SETUP_DATABASE_URL, user=APP_USER)  # the app = the limited user

from pathlib import Path  # noqa: E402 - after DATABASE_URL on purpose

import psycopg  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import database.connect as connect  # noqa: E402
from database.connect import database_connection  # noqa: E402
from database.setup_database import setup_database  # noqa: E402
from email_parsing.split_email import split_email  # noqa: E402
from main import app  # noqa: E402

SAMPLES_DIR = Path(__file__).parent / "sample_emails"


def sample_bytes(name: str) -> bytes:
    return (SAMPLES_DIR / name).read_bytes()


def split_sample(name: str) -> dict:
    return split_email(sample_bytes(name))


def main_header(result: dict, name: str) -> str | None:
    return next((h["value"] for h in result["headers"]["main"] if h["name"] == name), None)


def warning_codes(result: dict) -> set[str]:
    return {w["code"] for w in result["warnings"]}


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
