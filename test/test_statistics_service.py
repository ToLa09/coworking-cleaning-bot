from datetime import date, datetime
from unittest.mock import MagicMock, patch

from database.models import CleaningStatus
from services.statistics_service import (
    CleaningStatistics, TaskStatistics, MemberTaskStatistics,
    get_cleaning_statistics, get_member_task_statistics,
)


def transaction_mock():
    transaction = MagicMock()
    transaction.__enter__.return_value = MagicMock()
    transaction.__exit__.return_value = False
    return transaction


def test_get_cleaning_statistics_groups_tasks_and_deduplicates_participants():
    transaction = transaction_mock()
    completed_at = datetime(2026, 12, 10, 12, 0)
    rows = [
        (2, date(2026, 12, 8), date(2026, 12, 14), CleaningStatus.OPEN,
         20, "Küche", None, "Lisa", None),
        (2, date(2026, 12, 8), date(2026, 12, 14), CleaningStatus.OPEN,
         20, "Küche", None, "Max", "Muster"),
        (2, date(2026, 12, 8), date(2026, 12, 14), CleaningStatus.OPEN,
         21, "Boden", completed_at, None, None),
        (1, date(2026, 12, 1), date(2026, 12, 7), CleaningStatus.COMPLETED,
         None, None, None, None, None),
    ]
    with (
        patch("services.statistics_service.SessionLocal") as session_local,
        patch("services.statistics_service.StatisticsRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo_cls.return_value.get_cleaning_rows.return_value = rows
        result = get_cleaning_statistics()

    assert len(result) == 2
    assert result[0] == CleaningStatistics(
        start_date=date(2026, 12, 8), end_date=date(2026, 12, 14),
        status=CleaningStatus.OPEN,
        tasks=[
            TaskStatistics("Küche", None, ["Lisa", "Max Muster"]),
            TaskStatistics("Boden", completed_at, []),
        ],
    )
    assert result[1].tasks == []


def test_get_cleaning_statistics_empty():
    transaction = transaction_mock()
    with (
        patch("services.statistics_service.SessionLocal") as session_local,
        patch("services.statistics_service.StatisticsRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo_cls.return_value.get_cleaning_rows.return_value = []
        assert get_cleaning_statistics() == []


def test_get_member_task_statistics_maps_rows():
    transaction = transaction_mock()
    completed_at = datetime(2026, 12, 10, 12, 0)
    rows = [
        (date(2026, 12, 8), date(2026, 12, 14), CleaningStatus.OPEN, "Küche", None),
        (date(2026, 12, 1), date(2026, 12, 7), CleaningStatus.COMPLETED, "Boden", completed_at),
    ]
    with (
        patch("services.statistics_service.SessionLocal") as session_local,
        patch("services.statistics_service.StatisticsRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo_cls.return_value.get_member_task_rows.return_value = rows
        result = get_member_task_statistics(123)

    assert result == [
        MemberTaskStatistics(date(2026, 12, 8), date(2026, 12, 14), CleaningStatus.OPEN, "Küche", None),
        MemberTaskStatistics(date(2026, 12, 1), date(2026, 12, 7), CleaningStatus.COMPLETED, "Boden", completed_at),
    ]
    repo_cls.return_value.get_member_task_rows.assert_called_once_with(123)


def test_get_member_task_statistics_empty():
    transaction = transaction_mock()
    with (
        patch("services.statistics_service.SessionLocal") as session_local,
        patch("services.statistics_service.StatisticsRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo_cls.return_value.get_member_task_rows.return_value = []
        assert get_member_task_statistics(123) == []
