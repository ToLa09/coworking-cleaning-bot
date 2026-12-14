from datetime import timedelta, date

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from config import CLEANING_INTERVAL_WEEKS
from database.connection import SessionLocal
from database.models import CleaningStatus, Cleaning, Member
from database.repositories.cleanings import CleaningRepository
from database.repositories.participations import ParticipationRepository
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

        repository.update_dates(current_cleaning, new_start, new_end)
        return

def build_cleaning_message(
    start_date: date,
    end_date: date,
    participant_names: list[str],
) -> str:
    if start_date > date.today():
        title = "🧹 Nächste Reinigung"
    else:
        title = "🧹 Aktuelle Reinigung"

    text = (
        f"{title}\n\n"
        f"{start_date} – {end_date}\n\n"
        "👥 Teilnehmer:\n"
    )

    if participant_names:
        for name in participant_names:
            text += f"• {name}\n"
    else:
        text += "Noch niemand.\n"

    return text

def build_cleaning_keyboard(cleaning_id: int, member_id: int):
    with SessionLocal.begin() as session:
        repository = ParticipationRepository(session)

        if repository.is_participating(cleaning_id, member_id):
            keyboard = [
                [
                    InlineKeyboardButton(
                        "✅ Reinigung abschließen",
                        callback_data="complete_cleaning",
                    )
                ],
                [
                    InlineKeyboardButton(
                        "❌ Doch nicht mithelfen",
                        callback_data="revoke_participation",
                    )
                ],
            ]
        else:
            keyboard = [
                [
                    InlineKeyboardButton(
                        "🙋 Mithelfen",
                        callback_data="take_cleaning",
                    )
                ]
            ]

    return InlineKeyboardMarkup(keyboard)