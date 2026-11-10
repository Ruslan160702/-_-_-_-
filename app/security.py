from datetime import datetime, timedelta, timezone
import jwt
from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session
from app.config import settings
from app.database import SessionLocal
from app.models import User

ALGORITHM = "HS256"

def get_database():
    database = SessionLocal()
    try:
        yield database
    finally:
        database.close()

def authenticate_bot(authorization: str | None = Header(default=None)):
    if authorization != f"Bearer {settings.bot_shared_secret}":
        raise HTTPException(status_code=401, detail="Invalid bot credentials")

def create_access_token(user_id: int) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(days=30)
    return jwt.encode({"sub": str(user_id), "exp": expires_at}, settings.jwt_secret_key, algorithm=ALGORITHM)

def get_current_user(authorization: str | None = Header(default=None), database: Session = Depends(get_database)) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer token required")
    token = authorization.removeprefix("Bearer ")
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = database.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user
