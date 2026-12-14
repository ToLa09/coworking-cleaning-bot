from datetime import date
from unittest.mock import MagicMock, patch

from database.models import CleaningStatus
from services.cleaning_task_service import (
    ensure_tasks_for_cleaning, get_tasks_for_cleaning, get_task_participants,
    add_task_participation, revoke_task_participation,
    is_participating_in_task, complete_task,
)


def transaction_mock():
    transaction = MagicMock()
    transaction.__enter__.return_value = MagicMock()
    transaction.__exit__.return_value = False
    return transaction


def test_ensure_tasks_for_cleaning_creates_only_missing_tasks():
    transaction = transaction_mock()
    existing = [MagicMock(name="Boden"), MagicMock(name="Küche")]
    existing[0].name, existing[1].name = "Boden", "Küche"
    with (
        patch("services.cleaning_task_service.SessionLocal") as session_local,
        patch("services.cleaning_task_service.CleaningTaskRepository") as repo_cls,
        patch("services.cleaning_task_service.CLEANING_TASKS", ["Boden", "Küche", "Klo"]),
    ):
        session_local.begin.return_value = transaction
        repo = repo_cls.return_value
        repo.get_all_for_cleaning.return_value = existing
        ensure_tasks_for_cleaning(7)
        repo.create.assert_called_once_with(7, "Klo")


def test_get_tasks_for_cleaning():
    expected = [MagicMock()]
    with (
        patch("services.cleaning_task_service.SessionLocal") as session_local,
        patch("services.cleaning_task_service.CleaningTaskRepository") as repo_cls,
    ):
        session_local.return_value.__enter__.return_value = MagicMock()
        repo_cls.return_value.get_all_for_cleaning.return_value = expected
        assert get_tasks_for_cleaning(7) == expected


def test_get_task_participants():
    expected = [MagicMock()]
    with (
        patch("services.cleaning_task_service.SessionLocal") as session_local,
        patch("services.cleaning_task_service.ParticipationRepository") as repo_cls,
    ):
        session_local.return_value.__enter__.return_value = MagicMock()
        repo_cls.return_value.get_members_by_cleaning_task.return_value = expected
        assert get_task_participants(8) == expected


def test_add_revoke_and_check_task_participation():
    transaction = transaction_mock()
    with (
        patch("services.cleaning_task_service.SessionLocal") as session_local,
        patch("services.cleaning_task_service.ParticipationRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        add_task_participation(8, 9)
        repo_cls.return_value.add.assert_called_once_with(8, 9)
        revoke_task_participation(8, 9)
        repo_cls.return_value.remove.assert_called_once_with(8, 9)
        repo_cls.return_value.is_participating.return_value = True
        assert is_participating_in_task(8, 9) is True


def test_complete_task_marks_task_completed_but_not_cleaning_until_last_task():
    transaction = transaction_mock()
    task = MagicMock(id=4, cleaning_id=12, completed_at=None)
    cleaning = MagicMock(status=CleaningStatus.OPEN)
    with (
        patch("services.cleaning_task_service.SessionLocal") as session_local,
        patch("services.cleaning_task_service.CleaningTaskRepository") as task_repo_cls,
        patch("services.cleaning_task_service.CleaningRepository") as cleaning_repo_cls,
    ):
        session_local.begin.return_value = transaction
        task_repo = task_repo_cls.return_value
        task_repo.get_by_id.return_value = task
        task_repo.complete.return_value = True
        task_repo.are_all_completed.return_value = False
        assert complete_task(4) == (True, False)
        task_repo.complete.assert_called_once_with(4)
        cleaning_repo_cls.return_value.complete.assert_not_called()


def test_complete_task_completes_cleaning_and_creates_next_round():
    transaction = transaction_mock()
    task = MagicMock(id=4, cleaning_id=12, completed_at=None)
    cleaning = MagicMock(
        status=CleaningStatus.OPEN,
        start_date=date(2026, 12, 7), end_date=date(2026, 12, 13),
    )
    with (
        patch("services.cleaning_task_service.SessionLocal") as session_local,
        patch("services.cleaning_task_service.CleaningTaskRepository") as task_repo_cls,
        patch("services.cleaning_task_service.CleaningRepository") as cleaning_repo_cls,
        patch("services.cleaning_task_service.CLEANING_INTERVAL_WEEKS", 1),
    ):
        session_local.begin.return_value = transaction
        task_repo = task_repo_cls.return_value
        task_repo.get_by_id.return_value = task
        task_repo.complete.return_value = True
        task_repo.are_all_completed.return_value = True
        cleaning_repo = cleaning_repo_cls.return_value
        cleaning_repo.get_by_id.return_value = cleaning
        cleaning_repo.complete.return_value = True
        assert complete_task(4) == (True, True)
        cleaning_repo.complete.assert_called_once_with(12)
        cleaning_repo.create.assert_called_once_with(
            start_date=date(2026, 12, 14), end_date=date(2026, 12, 20)
        )


def test_complete_task_rejects_missing_or_already_completed_task():
    for task in (None, MagicMock(completed_at=date(2026, 12, 1))):
        transaction = transaction_mock()
        with (
            patch("services.cleaning_task_service.SessionLocal") as session_local,
            patch("services.cleaning_task_service.CleaningTaskRepository") as task_repo_cls,
            patch("services.cleaning_task_service.CleaningRepository"),
        ):
            session_local.begin.return_value = transaction
            task_repo_cls.return_value.get_by_id.return_value = task
            assert complete_task(4) == (False, False)
            task_repo_cls.return_value.complete.assert_not_called()


def test_complete_task_should_not_commit_task_if_cleaning_is_not_open():
    # Regression test: current service implementation returns failure after
    # completing the task. This test documents the required atomic behavior.
    transaction = transaction_mock()
    task = MagicMock(id=4, cleaning_id=12, completed_at=None)
    cleaning = MagicMock(status=CleaningStatus.COMPLETED)
    with (
        patch("services.cleaning_task_service.SessionLocal") as session_local,
        patch("services.cleaning_task_service.CleaningTaskRepository") as task_repo_cls,
        patch("services.cleaning_task_service.CleaningRepository") as cleaning_repo_cls,
    ):
        session_local.begin.return_value = transaction
        task_repo = task_repo_cls.return_value
        task_repo.get_by_id.return_value = task
        task_repo.are_all_completed.return_value = True
        cleaning_repo_cls.return_value.get_by_id.return_value = cleaning
        # The service must validate the cleaning before mutating the task.
        assert complete_task(4) == (False, False)
        task_repo.complete.assert_not_called()
