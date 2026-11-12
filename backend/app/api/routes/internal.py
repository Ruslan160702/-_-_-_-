from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.config import settings
from app.models import Habit, User
from app.security import authenticate_bot, get_database

router = APIRouter(prefix="/internal", tags=["internal"], dependencies=[Depends(authenticate_bot)])

@router.get("/due-reminders")
def list_due_reminders(database: Session = Depends(get_database)):
    current_utc = datetime.now(ZoneInfo("UTC"))
    due_habits = database.query(Habit, User).join(User, User.id == Habit.user_id).filter(
        Habit.active.is_(True), Habit.reminder_time.is_not(None)).all()
    reminders = []
    for habit, user in due_habits:
        try:
            local_now = current_utc.astimezone(ZoneInfo(user.timezone))
        except ZoneInfoNotFoundError:
            local_now = current_utc.astimezone(ZoneInfo(settings.timezone))
        habit_days = [int(day) for day in habit.weekdays.split(",") if day]
        if habit.reminder_time.strftime("%H:%M") == local_now.strftime("%H:%M") and local_now.weekday() in habit_days:
            reminders.append({"telegram_id": user.telegram_id, "habit_id": habit.id, "habit_name": habit.name})
    return reminders
