"""Shared helpers for the tests: load a sample email, split it, and a test client for the API.

The tests use their OWN database (mail_detector_test, made by dev/start-database.sh) —
never the real History. It is set here, before the server code is loaded.
"""

import os

os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", "postgresql://localhost:5432/mail_detector_test")

from pathlib import Path  # noqa: E402 — after DATABASE_URL on purpose

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import database.connect as connect  # noqa: E402
from database.connect import database_connection  # noqa: E402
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


@pytest.fixture(scope="session")
def client():
    return TestClient(app)


@pytest.fixture
def browser():
    """A NEW browser: no cookie yet, so it gets its own visitor ID (its own History)."""
    return TestClient(app)


@pytest.fixture
def empty_history():
    """Both History tables emptied before the test."""
    with database_connection() as connection:
        connection.execute("TRUNCATE saved_emails, activity_log")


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
