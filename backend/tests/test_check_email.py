"""Tests for the command-line script (backend/check_email.py): it prints the whole-email grade,
its exit code IS the level, and every link it prints is defanged (it leaves the app)."""

import json
import re

import pytest

from check_email import main
from conftest import SAMPLES_DIR


def run(capsys, *arguments) -> tuple[int, str, str]:
    code = main([str(argument) for argument in arguments])
    printed = capsys.readouterr()
    return code, printed.out, printed.err


@pytest.mark.parametrize("name, exit_code", [
    ("01-simple-phishing.eml", 3),        # Very High
    ("17-links-in-html.eml", 2),          # High
    ("18-wrapped-links.eml", 1),          # Medium
    ("22-normal-attachments.eml", 0),     # Low
])
def test_the_exit_code_is_the_level(capsys, name, exit_code):
    assert run(capsys, SAMPLES_DIR / name)[0] == exit_code


def test_the_summary_shows_the_grade_and_defangs_every_link(capsys):
    code, out, _ = run(capsys, SAMPLES_DIR / "01-simple-phishing.eml")
    assert "VERY HIGH RISK · 100/100" in out
    assert not re.search(r"\bhttps?://", out), out             # no live link anywhere


def test_hebrew(capsys):
    _, out, _ = run(capsys, SAMPLES_DIR / "01-simple-phishing.eml", "--language", "he")
    assert "100/100" in out and re.search("[א-ת]", out)


def test_json_is_valid_and_defanged(capsys):
    _, out, _ = run(capsys, SAMPLES_DIR / "01-simple-phishing.eml", "--json")
    data = json.loads(out)
    assert (data["verdict"]["score"], data["verdict"]["level"]) == (100, "veryHigh")
    assert data["links"][0]["url"].startswith("hxxp://")      # every link printed is defanged
    assert not re.search(r"\bhttps?://", out)


def test_a_missing_or_empty_file_exits_4(capsys, tmp_path):
    code, _, err = run(capsys, tmp_path / "no-such.eml")
    assert code == 4 and "no-such.eml" in err
    empty = tmp_path / "empty.eml"
    empty.write_bytes(b"")
    assert run(capsys, empty)[0] == 4
