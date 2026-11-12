import html
import logging
import os
import time

import requests
from telebot import TeleBot

from app.config import settings

API_URL = os.getenv("API_URL", "http://api:8000/api/v1")
bot = TeleBot(settings.telegram_bot_token)
logging.basicConfig(level=logging.INFO)

while True:
    try:
        response = requests.get(
            f"{API_URL}/internal/due-reminders",
            headers={"X-Bot-Secret": settings.bot_shared_secret},
            timeout=10,
        )
        response.raise_for_status()
        reminders = response.json()
        for item in reminders:
            bot.send_message(
                item["telegram_id"],
                (
                    "Напоминание: отметьте привычку "
                    f"<b>{html.escape(item['habit_name'])}</b> командой /list"
                ),
                parse_mode="HTML",
            )
        logging.info(
            "Проверка напоминаний завершена; отправлено: %s",
            len(reminders),
        )
        time.sleep(60)
    except requests.RequestException:
        logging.exception("API недоступен при проверке напоминаний")
        time.sleep(10)
    except Exception:
        logging.exception("Не удалось отправить напоминания")
        time.sleep(10)

