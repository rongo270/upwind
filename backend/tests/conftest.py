"""Shared helpers for the tests: load a sample email, split it, and a test client for the API."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from email_parsing.split_email import split_email
from main import app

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
