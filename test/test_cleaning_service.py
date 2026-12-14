from datetime import date
from unittest.mock import MagicMock, patch

from database.models import CleaningStatus
from services.cleaning_service import (
    complete_and_restart_cleaning,
    get_or_create_current_cleaning,
    get_all_cleanings,
    get_cleaning_by_id,
    shift_open_cleaning_for_weeks,
    build_cleaning_overview,
)


def transaction_mock():
    transaction = MagicMock()
    transaction.__enter__.return_value = MagicMock()
    transaction.__exit__.return_value = False
    return transaction


def test_complete_and_restart_cleaning_creates_next_round():
    transaction = transaction_mock()
    cleaning = MagicMock(
        id=1, status=CleaningStatus.OPEN,
        start_date=date(2026, 12, 7), end_date=date(2026, 12, 13),
    )
    new_cleaning = MagicMock(id=2)
    with (
        patch("services.cleaning_service.SessionLocal") as session_local,
        patch("services.cleaning_service.CleaningRepository") as repo_cls,
        patch("services.cleaning_service.CLEANING_INTERVAL_WEEKS", 1),
    ):
        session_local.begin.return_value = transaction
        repo = repo_cls.return_value
        repo.get_by_id.return_value = cleaning
        repo.complete.return_value = True
        repo.create.return_value = new_cleaning
        assert complete_and_restart_cleaning(1) == 2
    repo.complete.assert_called_once_with(1)
    repo.create.assert_called_once_with(
        start_date=date(2026, 12, 14), end_date=date(2026, 12, 20)
    )


def test_complete_and_restart_cleaning_returns_none_if_missing_or_not_open():
    for cleaning in (None, MagicMock(status=CleaningStatus.COMPLETED)):
        transaction = transaction_mock()
        with (
            patch("services.cleaning_service.SessionLocal") as session_local,
            patch("services.cleaning_service.CleaningRepository") as repo_cls,
        ):
            session_local.begin.return_value = transaction
            repo = repo_cls.return_value
            repo.get_by_id.return_value = cleaning
            assert complete_and_restart_cleaning(1) is None
            repo.complete.assert_not_called()
            repo.create.assert_not_called()


def test_complete_and_restart_cleaning_stops_if_repository_refuses_completion():
    transaction = transaction_mock()
    cleaning = MagicMock(
        status=CleaningStatus.OPEN,
        start_date=date(2026, 12, 7), end_date=date(2026, 12, 13),
    )
    with (
        patch("services.cleaning_service.SessionLocal") as session_local,
        patch("services.cleaning_service.CleaningRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo = repo_cls.return_value
        repo.get_by_id.return_value = cleaning
        repo.complete.return_value = False
        assert complete_and_restart_cleaning(1) is None
        repo.create.assert_not_called()


def test_get_or_create_current_cleaning_returns_existing():
    transaction = transaction_mock()
    existing = MagicMock()
    with (
        patch("services.cleaning_service.SessionLocal") as session_local,
        patch("services.cleaning_service.CleaningRepository") as repo_cls,
        patch("services.cleaning_service.get_current_week") as current_week,
    ):
        session_local.begin.return_value = transaction
        repo_cls.return_value.get_open.return_value = existing
        assert get_or_create_current_cleaning() == existing
        repo_cls.return_value.create.assert_not_called()
        current_week.assert_not_called()


def test_get_or_create_current_cleaning_creates_current_week():
    transaction = transaction_mock()
    start, end = date(2026, 12, 14), date(2026, 12, 20)
    created = MagicMock()
    with (
        patch("services.cleaning_service.SessionLocal") as session_local,
        patch("services.cleaning_service.CleaningRepository") as repo_cls,
        patch("services.cleaning_service.get_current_week", return_value=(start, end)),
    ):
        session_local.begin.return_value = transaction
        repo = repo_cls.return_value
        repo.get_open.return_value = None
        repo.create.return_value = created
        assert get_or_create_current_cleaning() == created
        repo.create.assert_called_once_with(start, end)


def test_get_all_cleanings():
    transaction = transaction_mock()
    expected = [MagicMock(), MagicMock()]
    with (
        patch("services.cleaning_service.SessionLocal") as session_local,
        patch("services.cleaning_service.CleaningRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo_cls.return_value.get_all.return_value = expected
        assert get_all_cleanings() == expected


def test_get_cleaning_by_id():
    transaction = transaction_mock()
    expected = MagicMock()
    with (
        patch("services.cleaning_service.SessionLocal") as session_local,
        patch("services.cleaning_service.CleaningRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo_cls.return_value.get_by_id.return_value = expected
        assert get_cleaning_by_id(42) == expected
        repo_cls.return_value.get_by_id.assert_called_once_with(42)


def test_shift_open_cleaning_for_weeks_updates_dates():
    transaction = transaction_mock()
    cleaning = MagicMock(
        id=17, start_date=date(2026, 12, 7), end_date=date(2026, 12, 13)
    )
    with (
        patch("services.cleaning_service.SessionLocal") as session_local,
        patch("services.cleaning_service.CleaningRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo_cls.return_value.get_open.return_value = cleaning
        shift_open_cleaning_for_weeks(2)
        repo_cls.return_value.update_dates.assert_called_once_with(
            17, date(2026, 12, 21), date(2026, 12, 27)
        )


def test_shift_open_cleaning_for_weeks_does_nothing_without_open_cleaning():
    transaction = transaction_mock()
    with (
        patch("services.cleaning_service.SessionLocal") as session_local,
        patch("services.cleaning_service.CleaningRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo_cls.return_value.get_open.return_value = None
        shift_open_cleaning_for_weeks(-1)
        repo_cls.return_value.update_dates.assert_not_called()


def test_build_cleaning_overview_shows_tasks_and_task_specific_buttons():
    cleaning = MagicMock(id=5, start_date=date(2026, 12, 14), end_date=date(2026, 12, 20))
    task_open = MagicMock(id=11, name="Küche", completed_at=None)
    task_done = MagicMock(id=12, name="Boden", completed_at=date(2026, 12, 15))
    participant = MagicMock(first_name="Max")
    with (
        patch("services.cleaning_service.get_tasks_for_cleaning", return_value=[task_open, task_done]),
        patch("services.cleaning_service.get_task_participants", side_effect=[[participant], []]),
        patch("services.cleaning_service.is_participating_in_task", return_value=True),
    ):
        text, markup = build_cleaning_overview(cleaning, 99)
    assert "Küche" in text and "Boden" in text
    assert "Max" in text
    assert "Erledigt" in text and "Offen" in text
    assert markup.inline_keyboard[0][0].callback_data == "task:leave:11"
    assert markup.inline_keyboard[0][1].callback_data == "task:complete:11"
    # Abgeschlossene Aufgaben bekommen keine Aktionsbuttons.
    assert len(markup.inline_keyboard) == 1
