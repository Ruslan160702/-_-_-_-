import html
import os
import time
import requests
import telebot
from telebot import types
from app.config import settings

API_URL = os.getenv("API_URL", "http://api:8000/api/v1")
bot = telebot.TeleBot(settings.telegram_bot_token, parse_mode="HTML")
tokens: dict[int, str] = {}

def api_headers(telegram_id: int):
    if telegram_id not in tokens:
        response = requests.post(f"{API_URL}/auth/telegram", json={"telegram_id": telegram_id, "timezone": settings.timezone},
            headers={"Authorization": f"Bearer {settings.bot_shared_secret}"}, timeout=10)
        response.raise_for_status()
        tokens[telegram_id] = response.json()["access_token"]
    return {"Authorization": f"Bearer {tokens[telegram_id]}"}

def request_api(method: str, path: str, telegram_id: int, **kwargs):
    response = requests.request(method, f"{API_URL}{path}", headers=api_headers(telegram_id), timeout=10, **kwargs)
    if response.status_code == 401:
        tokens.pop(telegram_id, None)
        response = requests.request(method, f"{API_URL}{path}", headers=api_headers(telegram_id), timeout=10, **kwargs)
    response.raise_for_status()
    return response.json() if response.content else None

def get_private_user(message):
    if message.chat.type != "private":
        bot.reply_to(message, "Напишите мне в личные сообщения, чтобы привычки оставались конфиденциальными.")
        return None
    return message.from_user.id

def format_habit(habit):
    days = "Пн Вт Ср Чт Пт Сб Вс".split()
    schedule = ", ".join(days[day] for day in habit["weekdays"])
    reminder = habit["reminder_time"][:5] if habit["reminder_time"] else "без напоминания"
    mark = "✅" if habit["completed_today"] else "⬜"
    return f"{mark} <b>{html.escape(habit['name'])}</b> — {habit['completed_count']}/{habit['goal_count']}\n   {schedule}; напоминание: {reminder}"

def send_habit_list(chat_id, telegram_id):
    habits = request_api("GET", "/habits", telegram_id)
    if not habits:
        bot.send_message(chat_id, "Список пока пуст. Добавьте привычку командой /add")
        return
    for habit in habits:
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        state = "Снять отметку" if habit["completed_today"] else "Выполнено"
        keyboard.add(types.InlineKeyboardButton(state, callback_data=f"toggle:{habit['id']}"),
            types.InlineKeyboardButton("Изменить", callback_data=f"edit:{habit['id']}"),
            types.InlineKeyboardButton("Удалить", callback_data=f"delete:{habit['id']}"))
        bot.send_message(chat_id, format_habit(habit), reply_markup=keyboard)

@bot.message_handler(commands=["start", "help"])
def show_help(message):
    if get_private_user(message) is None: return
    bot.reply_to(message, "<b>Трекер привычек</b>\n/list — список и отметки\n/add название | цель | дни | время\n/edit id | название | цель | дни | время\n/delete id — удалить привычку\n\nДни: Пн,Вт,Ср,Чт,Пт,Сб,Вс (или ежедневно). Время — ЧЧ:ММ либо -.\n/timezone Europe/Moscow — установить часовой пояс.")

@bot.message_handler(commands=["timezone"] )
def update_timezone_command(message):
    telegram_id = get_private_user(message)
    if telegram_id is None: return
    timezone_name = message.text.partition(" ")[2].strip()
    if not timezone_name:
        bot.reply_to(message, "Укажите IANA-часовой пояс, например /timezone Europe/Moscow")
        return
    try:
        response = request_api("PATCH", "/users/me/timezone", telegram_id, json={"timezone": timezone_name})
        updated_timezone = response.get("timezone")
        bot.reply_to(message, f"Часовой пояс обновлён: {updated_timezone}")
    except requests.RequestException:
        bot.reply_to(message, "Не удалось установить часовой пояс. Используйте имя из базы IANA, например Europe/Moscow.")

@bot.message_handler(commands=["list"])
def list_command(message):
    telegram_id = get_private_user(message)
    if telegram_id is not None:
        try: send_habit_list(message.chat.id, telegram_id)
        except requests.RequestException: bot.reply_to(message, "Сервис временно недоступен. Попробуйте позже.")

@bot.message_handler(commands=["add"])
def add_command(message):
    telegram_id = get_private_user(message)
    if telegram_id is None: return
    try:
        parts = message.text.partition(" ")[2].split("|")
        if len(parts) < 1 or not parts[0].strip(): raise ValueError()
        name = parts[0].strip()
        goal = int(parts[1].strip()) if len(parts) > 1 and parts[1].strip() else settings.habit_goal_default
        day_text = parts[2].strip().lower() if len(parts) > 2 else "ежедневно"
        weekdays = parse_days(day_text)
        reminder = parts[3].strip() if len(parts) > 3 else "-"
        if reminder == "-": reminder = None
        elif len(reminder) != 5 or reminder[2] != ":": raise ValueError()
        habit = request_api("POST", "/habits", telegram_id, json={"name": name, "goal_count": goal, "weekdays": weekdays, "reminder_time": reminder})
        bot.reply_to(message, "Добавлено:\n" + format_habit(habit))
    except (ValueError, IndexError): bot.reply_to(message, "Формат: /add название | цель | Пн,Ср,Пт | 09:00\nПример: /add Читать | 30 | ежедневно | 20:30")
    except requests.RequestException: bot.reply_to(message, "Не удалось сохранить привычку. Проверьте параметры и повторите.")

def parse_days(text: str):
    mapping = {"пн":0,"вт":1,"ср":2,"чт":3,"пт":4,"сб":5,"вс":6}
    if text in ("ежедневно", "каждый день", "все"): return list(range(7))
    names = [part.strip()[:2] for part in text.split(",")]
    if not names or any(name not in mapping for name in names): raise ValueError()
    return sorted(set(mapping[name] for name in names))

@bot.message_handler(commands=["edit"])
def edit_command(message):
    telegram_id = get_private_user(message)
    if telegram_id is None: return
    try:
        habit_id, rest = message.text.partition(" ")[2].split("|", 1)
        parts = rest.split("|")
        data = {"name": parts[0].strip(), "goal_count": int(parts[1].strip()), "weekdays": parse_days(parts[2].strip())}
        reminder = parts[3].strip() if len(parts) > 3 else "-"
        data["reminder_time"] = None if reminder == "-" else reminder
        habit = request_api("PATCH", f"/habits/{int(habit_id.strip())}", telegram_id, json=data)
        bot.reply_to(message, "Обновлено:\n" + format_habit(habit))
    except (ValueError, IndexError): bot.reply_to(message, "Формат: /edit id | название | цель | дни | время\nВремя '-' отключает напоминание.")
    except requests.RequestException: bot.reply_to(message, "Не удалось изменить привычку. Проверьте ID и повторите.")

@bot.message_handler(commands=["delete"])
def delete_command(message):
    telegram_id = get_private_user(message)
    if telegram_id is None: return
    try:
        habit_id = int(message.text.partition(" ")[2].strip())
        request_api("DELETE", f"/habits/{habit_id}", telegram_id)
        bot.reply_to(message, "Привычка удалена.")
    except (ValueError, requests.RequestException): bot.reply_to(message, "Не удалось удалить. Формат: /delete id")

@bot.callback_query_handler(func=lambda call: True)
def handle_button(call):
    if call.message.chat.type != "private":
        bot.answer_callback_query(call.id, "Недоступно в группах")
        return
    telegram_id = call.from_user.id
    try:
        action, value = call.data.split(":", 1)
        habit_id = int(value)
        if action in ("toggle", "edit", "delete"):
            habit = request_api("GET", f"/habits/{habit_id}", telegram_id)
            if action == "toggle":
                request_api("PUT", f"/habits/{habit_id}/completion", telegram_id, json={"completed": not habit["completed_today"]})
                bot.answer_callback_query(call.id, "Отметка обновлена")
                send_habit_list(call.message.chat.id, telegram_id)
            elif action == "delete":
                request_api("DELETE", f"/habits/{habit_id}", telegram_id)
                bot.answer_callback_query(call.id, "Привычка удалена")
                bot.edit_message_text("Привычка удалена.", call.message.chat.id, call.message.message_id)
            else:
                bot.answer_callback_query(call.id, "Используйте /edit id | название | цель | дни | время")
    except Exception:
        bot.answer_callback_query(call.id, "Не удалось выполнить действие")

if __name__ == "__main__":
    while True:
        try:
            bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=25)
        except Exception:
            time.sleep(5)








