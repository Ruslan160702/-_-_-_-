"""Business logic and response mapping for habit operations."""

from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Habit, HabitLog
from app.schemas import HabitView


def build_habit_view(
    habit: Habit,
    database: Session,
    requested_date: date,
) -> HabitView:
    completed_count = (
        database.query(func.count(HabitLog.id))
        .filter(
            HabitLog.habit_id == habit.id,
            HabitLog.completed.is_(True),
        )
        .scalar()
        or 0
    )
    daily_log = (
        database.query(HabitLog)
        .filter(
            HabitLog.habit_id == habit.id,
            HabitLog.habit_date == requested_date,
        )
        .one_or_none()
    )
    weekdays = [int(day) for day in habit.weekdays.split(",") if day]
    return HabitView(
        id=habit.id,
        name=habit.name,
        goal_count=habit.goal_count,
        completed_count=completed_count,
        weekdays=weekdays,
        reminder_time=habit.reminder_time,
        active=habit.active,
        completed_today=bool(daily_log and daily_log.completed),
    )
