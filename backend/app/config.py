from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    telegram_bot_token: str
    bot_shared_secret: str
    jwt_secret_key: str
    database_url: str = "postgresql+psycopg://habit:habit@database:5432/habits"
    timezone: str = "Asia/Almaty"
    habit_goal_default: int = 21

settings = Settings()
