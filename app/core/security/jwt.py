import datetime
from typing import Any

import jwt
from fastapi.security import OAuth2PasswordBearer

from app.config import MySettings
from app.core.security.auth_exceptions import AccessTokenExpiredError, InvalidTokenError

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/users/login/form", auto_error=False)


def generate_new_token(data: dict[str, Any], expires_delta: datetime.timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.datetime.now(datetime.UTC) + (
        expires_delta or datetime.timedelta(minutes=MySettings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, MySettings.JWT_SECRET, algorithm=MySettings.ALGORITHM)


def issue_access_and_refresh_tokens(user_id: str) -> tuple[str, str]:
    """Short-lived access token plus a long-lived refresh token."""
    access_token = generate_new_token({"sub": user_id, "type": "access"})
    refresh_token = generate_new_token(
        {"sub": user_id, "type": "refresh"},
        expires_delta=datetime.timedelta(minutes=MySettings.REFRESH_TOKEN_EXPIRE_MINUTES),
    )
    return access_token, refresh_token


def decode_token(token: str, *, expected_type: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, MySettings.JWT_SECRET, algorithms=[MySettings.ALGORITHM])
    except jwt.ExpiredSignatureError as e:
        raise AccessTokenExpiredError() from e
    except jwt.PyJWTError as e:
        raise InvalidTokenError(f"Invalid token: {e!s}") from e
    if payload.get("type") != expected_type or "sub" not in payload:
        raise InvalidTokenError("Wrong token type")
    return payload
