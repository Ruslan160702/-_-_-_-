from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, Security
from fastapi.security import (
    APIKeyHeader,
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.models import User

ALGORITHM = "HS256"
TOKEN_LIFETIME_DAYS = 30

bot_secret_header = APIKeyHeader(
    name="X-Bot-Secret",
    scheme_name="BotSecret",
    auto_error=False,
)
bearer_authentication = HTTPBearer(
    scheme_name="BearerAuth",
    auto_error=False,
)


def get_database():
    database = SessionLocal()
    try:
        yield database
    finally:
        database.close()


def authenticate_bot(bot_secret: str | None = Security(bot_secret_header)):
    if bot_secret != settings.bot_shared_secret:
        raise HTTPException(status_code=401, detail="Invalid bot credentials")


def create_access_token(user_id: int) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(
        days=TOKEN_LIFETIME_DAYS
    )
    return jwt.encode(
        {"sub": str(user_id), "exp": expires_at},
        settings.jwt_secret_key,
        algorithm=ALGORITHM,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Security(
        bearer_authentication
    ),
    database: Session = Depends(get_database),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Bearer token required")
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret_key,
            algorithms=[ALGORITHM],
        )
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = database.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user
