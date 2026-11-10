from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.models import User
from app.schemas import TokenView
from app.security import authenticate_bot, create_access_token, get_database

router = APIRouter(prefix="/auth", tags=["authentication"])

class TelegramIdentity(BaseModel):
    telegram_id: int
    timezone: str | None = None

@router.post("/telegram", response_model=TokenView, dependencies=[Depends(authenticate_bot)])
def authenticate_telegram(identity: TelegramIdentity, database: Session = Depends(get_database)):
    user = database.query(User).filter(User.telegram_id == identity.telegram_id).one_or_none()
    if user is None:
        user = User(telegram_id=identity.telegram_id, timezone=identity.timezone or "Asia/Almaty")
        database.add(user)
        database.commit()
        database.refresh(user)
    elif identity.timezone:
        user.timezone = identity.timezone
        database.commit()
    return TokenView(access_token=create_access_token(user.id), user_id=user.id)

