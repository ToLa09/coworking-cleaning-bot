from unittest.mock import MagicMock, patch

from services.member_service import (
    get_or_create_member, get_all_members, get_all_members_for_cleaning_task_id,
)


def transaction_mock():
    transaction = MagicMock()
    transaction.__enter__.return_value = MagicMock()
    transaction.__exit__.return_value = False
    return transaction


def test_get_or_create_member_returns_existing():
    transaction = transaction_mock()
    user = MagicMock(id=123)
    existing = MagicMock()
    with (
        patch("services.member_service.SessionLocal") as session_local,
        patch("services.member_service.MemberRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo = repo_cls.return_value
        repo.get_by_telegram_id.return_value = existing
        assert get_or_create_member(user) == existing
        repo.add.assert_not_called()


def test_get_or_create_member_creates_new():
    transaction = transaction_mock()
    user = MagicMock(id=123, first_name="Max", last_name="Mustermann", username="max")
    created = MagicMock()
    with (
        patch("services.member_service.SessionLocal") as session_local,
        patch("services.member_service.MemberRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo = repo_cls.return_value
        repo.get_by_telegram_id.return_value = None
        repo.add.return_value = created
        assert get_or_create_member(user) == created
        repo.add.assert_called_once_with(
            telegram_id=123, first_name="Max", last_name="Mustermann", username="max"
        )


def test_get_all_members():
    transaction = transaction_mock()
    expected = [MagicMock(), MagicMock()]
    with (
        patch("services.member_service.SessionLocal") as session_local,
        patch("services.member_service.MemberRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo_cls.return_value.get_all.return_value = expected
        assert get_all_members() == expected


def test_get_all_members_for_cleaning_id():
    transaction = transaction_mock()
    expected = [MagicMock()]
    with (
        patch("services.member_service.SessionLocal") as session_local,
        patch("services.member_service.MemberRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo_cls.return_value.get_all_for_cleaning_id.return_value = expected
        assert get_all_members_for_cleaning_task_id(42) == expected
        repo_cls.return_value.get_all_for_cleaning_id.assert_called_once_with(42)
