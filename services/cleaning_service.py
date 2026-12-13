from datetime import timedelta, date

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from config import CLEANING_INTERVAL_WEEKS
from database.connection import SessionLocal
from database.models import CleaningStatus, Cleaning, Member
from database.repositories.cleanings import CleaningRepository
from database.repositories.participations import ParticipationRepository
from services.date_service import get_current_week


def complete_and_restart_cleaning(cleaning: Cleaning) -> int | None:
    with SessionLocal.begin() as session:
        repository = CleaningRepository(session)

        if cleaning is None:
            return None

        if cleaning.status != CleaningStatus.OPEN:
            return None

        repository.complete(cleaning)

        interval = int(CLEANING_INTERVAL_WEEKS)

        new_cleaning = repository.create(
            start_date=cleaning.start_date + timedelta(weeks=interval),
            end_date=cleaning.end_date + timedelta(weeks=interval),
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

def shift_open_cleaning_for_weeks(number_of_weeks: int):
    with SessionLocal.begin() as session:
        repository = CleaningRepository(session)
        current_cleaning = repository.get_open()

        if not current_cleaning:
            return

        new_start = current_cleaning.start_date + timedelta(weeks=number_of_weeks)
        new_end = current_cleaning.end_date + timedelta(weeks=number_of_weeks)

        repository.update_dates(current_cleaning, new_start, new_end)
        return

def build_cleaning_message(cleaning: Cleaning, participants: list[Member]):
    if cleaning.start_date > date.today():
        title = "🧹 Nächste Reinigung"
    else:
        title = "🧹 Aktuelle Reinigung"

    text = (
        f"{title}\n\n"
        f"{cleaning.start_date} – {cleaning.end_date}\n\n"
        "👥 Teilnehmer:\n"
    )

    if participants:
        for member in participants:
            text += f"• {member.first_name}\n"
    else:
        text += "Noch niemand.\n"

    return text

def build_cleaning_keyboard(cleaning: Cleaning, member: Member):
    with SessionLocal.begin() as session:
        repository = ParticipationRepository(session)

        keyboard = []

        if repository.is_participating(cleaning.id, member.id):
            keyboard.append([
                InlineKeyboardButton(
                    "✅ Reinigung abschließen",
                    callback_data="complete_cleaning",
                )
            ])
            keyboard.append([
                InlineKeyboardButton(
                    "❌ Doch nicht mithelfen",
                    callback_data="revoke_participation",
                )
            ])
        else:
            keyboard.append([
                InlineKeyboardButton(
                    "🙋 Mithelfen",
                    callback_data="take_cleaning",
                )
            ])

    return InlineKeyboardMarkup(keyboard)