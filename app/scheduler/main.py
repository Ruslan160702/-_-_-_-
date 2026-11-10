import html
import os
import time
import requests
from telebot import TeleBot
from app.config import settings

API_URL = os.getenv("API_URL", "http://api:8000/api/v1")
bot = TeleBot(settings.telegram_bot_token)

while True:
    try:
        response = requests.get(f"{API_URL}/internal/due-reminders", headers={"Authorization": f"Bearer {settings.bot_shared_secret}"}, timeout=10)
        response.raise_for_status()
        for item in response.json():
            bot.send_message(item["telegram_id"], f"Напоминание: отметьте привычку <b>{html.escape(item['habit_name'])}</b> командой /list", parse_mode="HTML")
        time.sleep(60)
    except Exception:
        time.sleep(10)



