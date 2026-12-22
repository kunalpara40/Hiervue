"""Unit tests for SQLite user authentication and demo access."""

from pathlib import Path

from auth import authenticate_user, create_demo_user, create_user


def test_signup_and_login_flow(tmp_path: Path) -> None:
    db_file = tmp_path / "test_auth.db"

    ok, msg, user = create_user("Priya Sharma", "priya@example.com", "StrongPass123", db_path=db_file)
    assert ok is True
    assert user is not None
    assert user.email == "priya@example.com"

    # Duplicate email rejected
    ok_dup, msg_dup, _ = create_user("Priya Two", "PRIYA@example.com", "StrongPass123", db_path=db_file)
    assert ok_dup is False
    assert "already exists" in msg_dup.lower()

    # Correct credentials succeed
    ok_login, _, logged_in = authenticate_user("priya@example.com", "StrongPass123", db_path=db_file)
    assert ok_login is True
    assert logged_in is not None
    assert logged_in.full_name == "Priya Sharma"

    # Wrong password rejected
    ok_bad_pwd, _, bad_user = authenticate_user("priya@example.com", "WrongPass999", db_path=db_file)
    assert ok_bad_pwd is False
    assert bad_user is None

    # Unknown email rejected
    ok_bad_email, _, _ = authenticate_user("nobody@example.com", "StrongPass123", db_path=db_file)
    assert ok_bad_email is False


def test_signup_validation(tmp_path: Path) -> None:
    db_file = tmp_path / "test_auth_val.db"
    ok, _, _ = create_user("A", "bad-email", "short", db_path=db_file)
    assert ok is False

    ok2, _, _ = create_user("Alice", "alice@example.com", "1234567", db_path=db_file)
    assert ok2 is False


def test_demo_user() -> None:
    demo = create_demo_user()
    assert demo.is_demo is True
    assert demo.full_name == "HR Demo Guest"
