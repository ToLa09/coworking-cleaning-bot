from datetime import timedelta, date

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from config import CLEANING_INTERVAL_WEEKS
from database.connection import SessionLocal
from database.models import CleaningStatus, Cleaning, Member
from database.repositories.cleanings import CleaningRepository
from database.repositories.participations import ParticipationRepository
from services.cleaning_task_service import is_participating_in_task, get_task_participants, get_tasks_for_cleaning
from services.date_service import get_current_week


def complete_and_restart_cleaning(cleaning_id: int) -> int | None:
    with SessionLocal.begin() as session:
        repository = CleaningRepository(session)

        cleaning = repository.get_by_id(cleaning_id)

        if cleaning is None or cleaning.status != CleaningStatus.OPEN:
            return None

        start_date = cleaning.start_date
        end_date = cleaning.end_date

        if not repository.complete(cleaning_id):
            return None

        interval = int(CLEANING_INTERVAL_WEEKS)

        new_cleaning = repository.create(
            start_date=start_date + timedelta(weeks=interval),
            end_date=end_date + timedelta(weeks=interval),
        )

        return new_cleaning.id

def get_or_create_current_cleaning():
    with SessionLocal.begin() as session:
        repository = CleaningRepository(session)

        cleaning = repository.get_open()

        if cleaning:
            return cleaning

        start, end = get_current_week()

        cleaning = repository.create(
            start,
            end,
        )
        return cleaning

def get_all_cleanings():
    with SessionLocal.begin() as session:
        repository = CleaningRepository(session)
        return repository.get_all()

def get_cleaning_by_id(cleaning_id: int):
    with SessionLocal.begin() as session:
        repository = CleaningRepository(session)
        return repository.get_by_id(cleaning_id)

def shift_open_cleaning_for_weeks(number_of_weeks: int):
    with SessionLocal.begin() as session:
        repository = CleaningRepository(session)
        current_cleaning = repository.get_open()

        if not current_cleaning:
            return

        new_start = current_cleaning.start_date + timedelta(weeks=number_of_weeks)
        new_end = current_cleaning.end_date + timedelta(weeks=number_of_weeks)

        repository.update_dates(current_cleaning.id, new_start, new_end)
        return

def build_cleaning_overview(cleaning, member_id: int):
    text = (
        "🧹 Reinigung\n\n"
        f"{cleaning.start_date} – {cleaning.end_date}\n\n"
    )

    keyboard = []

    tasks = get_tasks_for_cleaning(cleaning.id)

    for task in tasks:
        participants = get_task_participants(task.id)

        text += f"**{task.name}**\n"

        if participants:
            names = ", ".join(
                member.first_name or "Unbekannt"
                for member in participants
            )
            text += f"👥 {names}\n"
        else:
            text += "👥 Noch niemand angemeldet\n"

        if task.completed_at is not None:
            text += "✅ Erledigt\n\n"
            continue

        text += "🟢 Offen\n\n"

        if is_participating_in_task(task.id, member_id):
            participation_button = InlineKeyboardButton(
                "❌ Austragen",
                callback_data=f"task:leave:{task.id}",
            )
        else:
            participation_button = InlineKeyboardButton(
                "🙋 Mithelfen",
                callback_data=f"task:join:{task.id}",
            )

        complete_button = InlineKeyboardButton(
            "✅ Erledigt",
            callback_data=f"task:complete:{task.id}",
        )

        keyboard.append([
            participation_button,
            complete_button,
        ])

    return text, InlineKeyboardMarkup(keyboard)