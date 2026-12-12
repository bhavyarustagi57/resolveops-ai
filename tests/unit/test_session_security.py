import pytest
from app.security import InvalidSessionCookie, SessionCookieManager


def test_session_cookie_round_trip_returns_the_opaque_token() -> None:
    manager = SessionCookieManager(secret_key="a" * 64, max_age_seconds=3600)

    signed = manager.sign("opaque-session-token")

    assert manager.unsign(signed) == "opaque-session-token"


def test_session_cookie_rejects_tampering() -> None:
    manager = SessionCookieManager(secret_key="a" * 64, max_age_seconds=3600)
    signed = manager.sign("opaque-session-token")

    with pytest.raises(InvalidSessionCookie):
        manager.unsign(f"{signed}tampered")
