from datetime import date, time
from pydantic import BaseModel, Field, field_validator

class HabitCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    goal_count: int = Field(default=21, ge=1, le=10000)
    weekdays: list[int] = Field(default_factory=lambda: list(range(7)), min_length=1, max_length=7)
    reminder_time: time | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, name):
        name = name.strip()
        if not name:
            raise ValueError("Название привычки не может быть пустым")
        return name

    @field_validator("weekdays")
    @classmethod
    def validate_weekdays(cls, days):
        if any(day < 0 or day > 6 for day in days) or len(set(days)) != len(days):
            raise ValueError("Дни недели задаются числами от 0 до 6 без повторов")
        return sorted(days)

class HabitUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    goal_count: int | None = Field(default=None, ge=1, le=10000)
    weekdays: list[int] | None = Field(default=None, min_length=1, max_length=7)
    reminder_time: time | None = None
    active: bool | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, name):
        if name is not None:
            name = name.strip()
            if not name:
                raise ValueError("Название привычки не может быть пустым")
        return name

    @field_validator("weekdays")
    @classmethod
    def validate_weekdays(cls, days):
        if days is not None and (any(day < 0 or day > 6 for day in days) or len(set(days)) != len(days)):
            raise ValueError("Дни недели задаются числами от 0 до 6 без повторов")
        return sorted(days) if days is not None else days

class HabitView(BaseModel):
    id: int
    name: str
    goal_count: int
    completed_count: int
    weekdays: list[int]
    reminder_time: time | None
    active: bool
    completed_today: bool = False

class CompletionUpdate(BaseModel):
    completed: bool
    habit_date: date | None = None

class TokenView(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    expires_in: int = 30 * 24 * 60 * 60
