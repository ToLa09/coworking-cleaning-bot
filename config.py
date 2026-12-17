import os

from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CLEANING_INTERVAL_WEEKS = int(
    os.getenv("CLEANING_INTERVAL_WEEKS", "1")
)

ADMIN_IDS = {
    int(user_id)
    for user_id in os.getenv("ADMIN_IDS", "").split(",")
    if user_id
}

GROUP_CHAT_ID = int(os.getenv("GROUP_CHAT_ID", "0"))
SHIFT_CLEANING = 0

CLEANING_TASKS = [
    task.strip()
    for task in os.getenv(
        "CLEANING_TASKS",
        "Boden,Küche,Klo,Müll"
    ).split(",")
    if task.strip()
]
