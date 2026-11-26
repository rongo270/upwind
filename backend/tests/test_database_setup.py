"""Tests for the database setup (database/setup_database.py) and the app's LIMITED user:
the setup can run again and again; the app user has EXACTLY read / add / delete on our 2 tables —
and can't create, change, empty or drop tables, make users or databases, or read the password table.

Uses the test database (conftest.py): the setup ran as the main user, the app runs as mail_detector_app.
"""

import os
import uuid

import psycopg
import pytest

from conftest import APP_USER, SETUP_DATABASE_URL
from database import setup_database as setup_command  # (not "setup_module": a special name to pytest)
from database.setup_database import setup_database

pytestmark = pytest.mark.usefixtures("empty_history")


def app_user_connection():
    """A connection as the app's limited user — each command on its own (autocommit)."""
    return psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)


def test_the_tests_really_run_as_the_limited_user():
    with app_user_connection() as connection:
        assert connection.execute("SELECT current_user").fetchone()[0] == APP_USER
        is_superuser = connection.execute("SELECT rolsuper FROM pg_roles WHERE rolname = current_user").fetchone()[0]
        assert is_superuser is False


def test_the_setup_can_run_again_and_again_and_keeps_the_rows(setup_connection):
    email_id = uuid.uuid4()
    with app_user_connection() as connection:
        connection.execute(
            "INSERT INTO saved_emails (id, visitor_id, level, score) VALUES (%s, %s, 'low', 5)",
            (email_id, uuid.uuid4()))

    setup_database(setup_connection, APP_USER)
    setup_database(setup_connection, APP_USER)

    with app_user_connection() as connection:
        assert connection.execute("SELECT count(*) FROM saved_emails WHERE id = %s", (email_id,)).fetchone()[0] == 1


def test_the_app_user_has_exactly_read_add_delete_on_the_two_tables(setup_connection):
    rights = setup_connection.execute(
        "SELECT table_name, privilege_type FROM information_schema.role_table_grants WHERE grantee = %s",
        (APP_USER,)).fetchall()
    assert set(rights) == {
        (table, right)
        for table in ("saved_emails", "activity_log")
        for right in ("SELECT", "INSERT", "DELETE")
    }


def test_extra_rights_given_by_hand_are_taken_away_by_the_setup(setup_connection):
    setup_connection.execute(f"GRANT UPDATE, TRUNCATE ON saved_emails TO {APP_USER}")
    setup_connection.commit()

    setup_database(setup_connection, APP_USER)

    rights = setup_connection.execute(
        "SELECT privilege_type FROM information_schema.role_table_grants WHERE grantee = %s AND table_name = 'saved_emails'",
        (APP_USER,)).fetchall()
    assert {right for (right,) in rights} == {"SELECT", "INSERT", "DELETE"}


def test_the_app_user_can_read_add_and_delete():
    email_id, visitor_id = uuid.uuid4(), uuid.uuid4()
    with app_user_connection() as connection:
        connection.execute(
            "INSERT INTO saved_emails (id, visitor_id, level, score) VALUES (%s, %s, 'high', 70)", (email_id, visitor_id))
        connection.execute(
            "INSERT INTO activity_log (visitor_id, action, email_id) VALUES (%s, 'scanFinished', %s)", (visitor_id, email_id))
        assert connection.execute("SELECT score FROM saved_emails WHERE id = %s", (email_id,)).fetchone()[0] == 70

        # Deleting the email empties the activity row's email_id (ON DELETE SET NULL) —
        # the database does that itself, so the app user needs no UPDATE right for it.
        connection.execute("DELETE FROM saved_emails WHERE id = %s", (email_id,))
        assert connection.execute(
            "SELECT email_id FROM activity_log WHERE visitor_id = %s", (visitor_id,)).fetchone()[0] is None


@pytest.mark.parametrize("command", [
    "CREATE TABLE sneaky (x int)",
    "DROP TABLE saved_emails",
    "TRUNCATE activity_log",
    "UPDATE saved_emails SET score = 0",
    "ALTER TABLE saved_emails ADD COLUMN sneaky int",
    "CREATE INDEX sneaky ON saved_emails (score)",
    "CREATE ROLE sneaky",
    "CREATE DATABASE sneaky",
    "SELECT * FROM pg_authid",  # the table of password hashes
])
def test_the_app_user_cannot(command):
    with app_user_connection() as connection, pytest.raises(psycopg.errors.InsufficientPrivilege):
        connection.execute(command)


def test_a_password_is_stored_only_as_a_hash(setup_connection):
    password = "test-only-" + uuid.uuid4().hex
    try:
        setup_database(setup_connection, APP_USER, password)
        stored = setup_connection.execute(
            "SELECT rolpassword FROM pg_authid WHERE rolname = %s", (APP_USER,)).fetchone()[0]
        assert stored.startswith("SCRAM-SHA-256$")
        assert password not in stored
    finally:
        setup_connection.rollback()
        setup_connection.execute(f"ALTER ROLE {APP_USER} PASSWORD NULL")  # back to the Mac's no-password login
        setup_connection.commit()


def test_the_setup_command_says_done(monkeypatch, capsys):
    monkeypatch.setenv("SETUP_DATABASE_URL", SETUP_DATABASE_URL)
    monkeypatch.delenv("APP_DATABASE_PASSWORD", raising=False)
    assert setup_command.main() == 0
    assert "Database setup done" in capsys.readouterr().out


def test_the_setup_command_fails_clearly_when_the_database_is_unreachable(monkeypatch, capsys):
    monkeypatch.setenv("SETUP_DATABASE_URL", "postgresql://localhost:1/nowhere")
    assert setup_command.main() == 1
    assert "Database setup FAILED" in capsys.readouterr().err
