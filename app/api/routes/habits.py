from datetime import date, datetime
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models import Habit, HabitLog, User
from app.schemas import CompletionUpdate, HabitCreate, HabitUpdate, HabitView
from app.security import get_current_user, get_database

router = APIRouter(prefix="/habits", tags=["habits"])

def user_today(user: User) -> date:
    return datetime.now(ZoneInfo(user.timezone)).date()

def to_view(habit: Habit, database: Session, requested_date: date) -> HabitView:
    completed_count = database.query(func.count(HabitLog.id)).filter(HabitLog.habit_id == habit.id, HabitLog.completed.is_(True)).scalar() or 0
    today_log = database.query(HabitLog).filter(HabitLog.habit_id == habit.id, HabitLog.habit_date == requested_date).one_or_none()
    return HabitView(id=habit.id, name=habit.name, goal_count=habit.goal_count, completed_count=completed_count,
        weekdays=[int(day) for day in habit.weekdays.split(",") if day != ""], reminder_time=habit.reminder_time,
        active=habit.active, completed_today=bool(today_log and today_log.completed))

@router.post("", response_model=HabitView, status_code=201)
def create_habit(data: HabitCreate, user: User = Depends(get_current_user), database: Session = Depends(get_database)):
    habit = Habit(user_id=user.id, name=data.name.strip(), goal_count=data.goal_count,
        weekdays=",".join(map(str, data.weekdays)), reminder_time=data.reminder_time)
    database.add(habit)
    database.commit()
    database.refresh(habit)
    return to_view(habit, database, user_today(user))

@router.get("", response_model=list[HabitView])
def list_habits(include_inactive: bool = False, user: User = Depends(get_current_user), database: Session = Depends(get_database)):
    query = database.query(Habit).filter(Habit.user_id == user.id)
    if not include_inactive:
        query = query.filter(Habit.active.is_(True))
    return [to_view(habit, database, date.today()) for habit in query.order_by(Habit.id).all()]

@router.get("/{habit_id}", response_model=HabitView)
def get_habit(habit_id: int, user: User = Depends(get_current_user), database: Session = Depends(get_database)):
    habit = database.query(Habit).filter(Habit.id == habit_id, Habit.user_id == user.id).one_or_none()
    if habit is None:
        raise HTTPException(status_code=404, detail="Habit not found")
    return to_view(habit, database, user_today(user))

@router.patch("/{habit_id}", response_model=HabitView)
def update_habit(habit_id: int, data: HabitUpdate, user: User = Depends(get_current_user), database: Session = Depends(get_database)):
    habit = database.query(Habit).filter(Habit.id == habit_id, Habit.user_id == user.id).one_or_none()
    if habit is None:
        raise HTTPException(status_code=404, detail="Habit not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        if field == "weekdays" and value is not None:
            value = ",".join(map(str, value))
        if field == "name" and value is not None:
            value = value.strip()
        setattr(habit, field, value)
    database.commit()
    database.refresh(habit)
    return to_view(habit, database, user_today(user))

@router.delete("/{habit_id}", status_code=204)
def delete_habit(habit_id: int, user: User = Depends(get_current_user), database: Session = Depends(get_database)):
    habit = database.query(Habit).filter(Habit.id == habit_id, Habit.user_id == user.id).one_or_none()
    if habit is None:
        raise HTTPException(status_code=404, detail="Habit not found")
    database.delete(habit)
    database.commit()

@router.put("/{habit_id}/completion", response_model=HabitView)
def set_completion(habit_id: int, data: CompletionUpdate, user: User = Depends(get_current_user), database: Session = Depends(get_database)):
    habit = database.query(Habit).filter(Habit.id == habit_id, Habit.user_id == user.id).one_or_none()
    if habit is None:
        raise HTTPException(status_code=404, detail="Habit not found")
    target_date = data.habit_date or user_today(user)
    habit_weekdays = [int(day) for day in habit.weekdays.split(',') if day]
    if target_date.weekday() not in habit_weekdays:
        raise HTTPException(status_code=400, detail="This habit is not scheduled for that day")
    log = database.query(HabitLog).filter(HabitLog.habit_id == habit.id, HabitLog.habit_date == target_date).one_or_none()
    if log is None:
        log = HabitLog(habit_id=habit.id, habit_date=target_date, completed=data.completed)
        database.add(log)
    else:
        log.completed = data.completed
    database.flush()
    if data.completed:
        completed_count = database.query(func.count(HabitLog.id)).filter(HabitLog.habit_id == habit.id, HabitLog.completed.is_(True)).scalar() or 0
        if completed_count >= habit.goal_count:
            habit.active = False
    elif habit.active is False:
        completed_count = database.query(func.count(HabitLog.id)).filter(HabitLog.habit_id == habit.id, HabitLog.completed.is_(True)).scalar() or 0
        if completed_count < habit.goal_count:
            habit.active = True
    database.commit()
    database.refresh(habit)
    return to_view(habit, database, target_date)




