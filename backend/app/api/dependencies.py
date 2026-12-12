from datetime import UTC, datetime
from typing import Annotated

from fastapi import Cookie, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db_session
from app.errors import AppError
from app.models import DemoSession
from app.security import InvalidSessionCookie, SessionCookieManager, hash_session_token

DbSession = Annotated[Session, Depends(get_db_session)]
settings = get_settings()
cookie_manager = SessionCookieManager(
    settings.session_signing_key.get_secret_value(), settings.session_max_age_seconds
)


def require_demo_session(
    db: DbSession,
    signed_cookie: Annotated[str | None, Cookie(alias="resolveops_session")] = None,
) -> DemoSession:
    if not signed_cookie:
        raise AppError("AUTHENTICATION_REQUIRED", "A demo session is required", 401)
    try:
        opaque_token = cookie_manager.unsign(signed_cookie)
    except InvalidSessionCookie as exc:
        raise AppError(
            "AUTHENTICATION_REQUIRED", "Demo session is invalid or expired", 401
        ) from exc
    demo_session = db.scalar(
        select(DemoSession).where(
            DemoSession.token_hash == hash_session_token(opaque_token),
            DemoSession.expires_at > datetime.now(UTC),
        )
    )
    if demo_session is None:
        raise AppError("AUTHENTICATION_REQUIRED", "Demo session is invalid or expired", 401)
    return demo_session


CurrentSession = Annotated[DemoSession, Depends(require_demo_session)]
