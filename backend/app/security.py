from hashlib import sha256

from itsdangerous import BadSignature, SignatureExpired, TimestampSigner


class InvalidSessionCookie(ValueError):
    """Raised when a session cookie cannot be authenticated."""


class SessionCookieManager:
    def __init__(self, secret_key: str, max_age_seconds: int) -> None:
        if len(secret_key) < 32:
            raise ValueError("Session signing key must contain at least 32 characters")
        self._signer = TimestampSigner(secret_key, salt="resolveops-session-v1")
        self._max_age_seconds = max_age_seconds

    def sign(self, opaque_token: str) -> str:
        return self._signer.sign(opaque_token.encode()).decode()

    def unsign(self, signed_token: str) -> str:
        try:
            return self._signer.unsign(
                signed_token.encode(), max_age=self._max_age_seconds
            ).decode()
        except (BadSignature, SignatureExpired) as exc:
            raise InvalidSessionCookie("Invalid or expired session") from exc


def hash_session_token(opaque_token: str) -> str:
    return sha256(opaque_token.encode()).hexdigest()
