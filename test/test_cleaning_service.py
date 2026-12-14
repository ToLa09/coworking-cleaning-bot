
from datetime import date, timedelta
from json.decoder import NaN
from unittest.mock import MagicMock, patch

from telegram import InlineKeyboardMarkup

from database.models import CleaningStatus
from services.cleaning_service import (
    complete_and_restart_cleaning,
    get_or_create_current_cleaning,
    get_all_cleanings,
    get_cleaning_by_id,
    shift_open_cleaning_for_weeks,
    build_cleaning_message,
    build_cleaning_keyboard,
)


def setup_service_mocks():
    mock_session = MagicMock()
    mock_transaction = MagicMock()
    mock_transaction.__enter__.return_value = mock_session
    mock_transaction.__exit__.return_value = False

    return mock_session, mock_transaction


def test_complete_and_restart_cleaning():
    _, mock_transaction = setup_service_mocks()

    cleaning = MagicMock()
    cleaning.id = 1

    managed_cleaning = MagicMock()
    managed_cleaning.id = 1
    managed_cleaning.status = CleaningStatus.OPEN
    managed_cleaning.start_date = date(2026, 12, 7)
    managed_cleaning.end_date = date(2026, 12, 13)

    new_cleaning = MagicMock()
    new_cleaning.id = 2

    with (
        patch("services.cleaning_service.SessionLocal") as mock_session_local,
        patch("services.cleaning_service.CleaningRepository") as mock_repository,
        patch("services.cleaning_service.CLEANING_INTERVAL_WEEKS", 1),
    ):
        mock_session_local.begin.return_value = mock_transaction
        repo = mock_repository.return_value
        repo.get_by_id.return_value = managed_cleaning
        repo.create.return_value = new_cleaning

        result = complete_and_restart_cleaning(cleaning.id)

    assert result == 2
    repo.get_by_id.assert_called_once_with(1)
    repo.complete.assert_called_once_with(managed_cleaning.id)
    repo.create.assert_called_once_with(
        start_date=date(2026, 12, 14),
        end_date=date(2026, 12, 20),
    )

def test_complete_and_restart_cleaning_already_completed():
    _, mock_transaction = setup_service_mocks()

    cleaning = MagicMock()
    cleaning.id = 1

    managed_cleaning = MagicMock()
    managed_cleaning.status = CleaningStatus.COMPLETED

    with (
        patch("services.cleaning_service.SessionLocal") as mock_session_local,
        patch("services.cleaning_service.CleaningRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction
        repo = mock_repository.return_value
        repo.get_by_id.return_value = managed_cleaning

        result = complete_and_restart_cleaning(cleaning.id)

    assert result is None
    repo.complete.assert_not_called()
    repo.create.assert_not_called()


def test_complete_and_restart_cleaning_not_found():
    _, mock_transaction = setup_service_mocks()

    cleaning = MagicMock()
    cleaning.id = 1

    with (
        patch("services.cleaning_service.SessionLocal") as mock_session_local,
        patch("services.cleaning_service.CleaningRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction
        mock_repository.return_value.get_by_id.return_value = None

        result = complete_and_restart_cleaning(cleaning.id)

    assert result is None


def test_get_or_create_current_cleaning_existing():
    _, mock_transaction = setup_service_mocks()
    expected_cleaning = MagicMock()

    with (
        patch("services.cleaning_service.SessionLocal") as mock_session_local,
        patch("services.cleaning_service.CleaningRepository") as mock_repository,
        patch("services.cleaning_service.get_current_week") as mock_week,
    ):
        mock_session_local.begin.return_value = mock_transaction
        mock_repository.return_value.get_open.return_value = expected_cleaning

        result = get_or_create_current_cleaning()

    assert result == expected_cleaning
    mock_repository.return_value.create.assert_not_called()
    mock_week.assert_not_called()


def test_get_or_create_current_cleaning_new():
    _, mock_transaction = setup_service_mocks()
    expected_cleaning = MagicMock()
    start = date(2026, 12, 14)
    end = date(2026, 12, 20)

    with (
        patch("services.cleaning_service.SessionLocal") as mock_session_local,
        patch("services.cleaning_service.CleaningRepository") as mock_repository,
        patch("services.cleaning_service.get_current_week", return_value=(start, end)),
    ):
        mock_session_local.begin.return_value = mock_transaction
        repo = mock_repository.return_value
        repo.get_open.return_value = None
        repo.create.return_value = expected_cleaning

        result = get_or_create_current_cleaning()

    assert result == expected_cleaning
    repo.create.assert_called_once_with(start, end)


def test_get_all_cleanings():
    _, mock_transaction = setup_service_mocks()
    expected_cleanings = [MagicMock(), MagicMock()]

    with (
        patch("services.cleaning_service.SessionLocal") as mock_session_local,
        patch("services.cleaning_service.CleaningRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction
        mock_repository.return_value.get_all.return_value = expected_cleanings

        result = get_all_cleanings()

    assert result == expected_cleanings


def test_get_cleaning_by_id():
    _, mock_transaction = setup_service_mocks()
    expected_cleaning = MagicMock()

    with (
        patch("services.cleaning_service.SessionLocal") as mock_session_local,
        patch("services.cleaning_service.CleaningRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction
        mock_repository.return_value.get_by_id.return_value = expected_cleaning

        result = get_cleaning_by_id(42)

    assert result == expected_cleaning
    mock_repository.return_value.get_by_id.assert_called_once_with(42)


def test_shift_open_cleaning_for_weeks():
    _, mock_transaction = setup_service_mocks()

    cleaning = MagicMock()
    cleaning.start_date = date(2026, 12, 7)
    cleaning.end_date = date(2026, 12, 13)

    with (
        patch("services.cleaning_service.SessionLocal") as mock_session_local,
        patch("services.cleaning_service.CleaningRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction
        mock_repository.return_value.get_open.return_value = cleaning

        shift_open_cleaning_for_weeks(2)

    mock_repository.return_value.update_dates.assert_called_once_with(
        cleaning,
        date(2026, 12, 21),
        date(2026, 12, 27),
    )


def test_shift_open_cleaning_for_weeks_no_open_cleaning():
    _, mock_transaction = setup_service_mocks()

    with (
        patch("services.cleaning_service.SessionLocal") as mock_session_local,
        patch("services.cleaning_service.CleaningRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction
        mock_repository.return_value.get_open.return_value = None

        result = shift_open_cleaning_for_weeks(2)

    assert result is None
    mock_repository.return_value.update_dates.assert_not_called()


def test_build_cleaning_message_current():
    cleaning = MagicMock()
    cleaning.start_date = date.today()
    cleaning.end_date = date.today() + timedelta(days=6)

    member1 = MagicMock()
    member1.first_name = "Max"
    member2 = MagicMock()
    member2.first_name = "Lisa"

    result = build_cleaning_message(cleaning.start_date, cleaning.end_date, [member1.first_name, member2.first_name])

    assert "Aktuelle Reinigung" in result
    assert "Max" in result
    assert "Lisa" in result
    assert "Teilnehmer" in result


def test_build_cleaning_message_upcoming():
    cleaning = MagicMock()
    cleaning.start_date = date.today() + timedelta(days=7)
    cleaning.end_date = date.today() + timedelta(days=13)

    result = build_cleaning_message(cleaning.start_date, cleaning.end_date, [])

    assert "Nächste Reinigung" in result
    assert "Noch niemand." in result


def test_build_cleaning_keyboard_participating():
    _, mock_transaction = setup_service_mocks()

    cleaning = MagicMock()
    cleaning.id = 1
    member = MagicMock()
    member.id = 123

    with (
        patch("services.cleaning_service.SessionLocal") as mock_session_local,
        patch("services.cleaning_service.ParticipationRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction
        mock_repository.return_value.is_participating.return_value = True

        result = build_cleaning_keyboard(cleaning.id, member.id)

    assert isinstance(result, InlineKeyboardMarkup)
    assert len(result.inline_keyboard) == 2
    assert result.inline_keyboard[0][0].callback_data == "complete_cleaning"
    assert result.inline_keyboard[1][0].callback_data == "revoke_participation"


def test_build_cleaning_keyboard_not_participating():
    _, mock_transaction = setup_service_mocks()

    cleaning = MagicMock()
    cleaning.id = 1
    member = MagicMock()
    member.id = 123

    with (
        patch("services.cleaning_service.SessionLocal") as mock_session_local,
        patch("services.cleaning_service.ParticipationRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction
        mock_repository.return_value.is_participating.return_value = False

        result = build_cleaning_keyboard(cleaning.id, member.id)

    assert isinstance(result, InlineKeyboardMarkup)
    assert len(result.inline_keyboard) == 1
    assert result.inline_keyboard[0][0].callback_data == "take_cleaning"
