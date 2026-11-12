from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session
from app.models import User
from app.security import get_current_user, get_database

router = APIRouter(prefix="/users", tags=["users"])
class TimezoneUpdate(BaseModel):
    timezone: str
    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value):
        try: ZoneInfo(value)
        except ZoneInfoNotFoundError: raise ValueError("Неизвестный часовой пояс")
        return value

@router.patch("/me/timezone")
def update_timezone(data: TimezoneUpdate, user: User = Depends(get_current_user), database: Session = Depends(get_database)):
    user.timezone = data.timezone
    database.commit()
    return {"timezone": user.timezone}
