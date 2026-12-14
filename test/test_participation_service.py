from unittest.mock import MagicMock, patch

from services.participation_service import (
    get_participations_for_member, add_participation,
    revoke_participation, is_participating_member,
)


def transaction_mock():
    transaction = MagicMock()
    transaction.__enter__.return_value = MagicMock()
    transaction.__exit__.return_value = False
    return transaction


def test_get_participations_for_member():
    transaction = transaction_mock()
    expected = [MagicMock(), MagicMock()]
    with (
        patch("services.participation_service.SessionLocal") as session_local,
        patch("services.participation_service.ParticipationRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo_cls.return_value.get_participations_by_member_id.return_value = expected
        assert get_participations_for_member(123) == expected
        repo_cls.return_value.get_participations_by_member_id.assert_called_once_with(123)


def test_add_participation_uses_task_then_member_id():
    transaction = transaction_mock()
    with (
        patch("services.participation_service.SessionLocal") as session_local,
        patch("services.participation_service.ParticipationRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        add_participation(member_id=123, cleaning_id=456)
        repo_cls.return_value.add.assert_called_once_with(456, 123)


def test_revoke_participation_uses_task_then_member_id():
    transaction = transaction_mock()
    with (
        patch("services.participation_service.SessionLocal") as session_local,
        patch("services.participation_service.ParticipationRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        revoke_participation(member_id=123, cleaning_id=456)
        repo_cls.return_value.remove.assert_called_once_with(456, 123)


def test_is_participating_member():
    transaction = transaction_mock()
    with (
        patch("services.participation_service.SessionLocal") as session_local,
        patch("services.participation_service.ParticipationRepository") as repo_cls,
    ):
        session_local.begin.return_value = transaction
        repo_cls.return_value.is_participating.return_value = True
        assert is_participating_member(123, 456) is True
        repo_cls.return_value.is_participating.assert_called_once_with(456, 123)
