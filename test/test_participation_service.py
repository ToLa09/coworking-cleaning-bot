
from unittest.mock import MagicMock, patch

from services.participation_service import (
    get_participations_for_member,
    add_participation,
    revoke_participation,
    is_participating_member,
)


def setup_service_mocks():
    mock_session = MagicMock()
    mock_transaction = MagicMock()
    mock_transaction.__enter__.return_value = mock_session
    mock_transaction.__exit__.return_value = False

    return mock_session, mock_transaction


def test_get_cleanings_for_member():
    _, mock_transaction = setup_service_mocks()
    member = MagicMock()
    member.id = 123
    expected_participations = [MagicMock(), MagicMock()]

    with (
        patch("services.participation_service.SessionLocal") as mock_session_local,
        patch("services.participation_service.ParticipationRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction
        mock_repository.return_value.get_participations_by_member_id.return_value = (
            expected_participations
        )

        result = get_participations_for_member(member)

    assert result == expected_participations
    mock_repository.return_value.get_participations_by_member_id.assert_called_once_with(member)


def test_add_participation():
    _, mock_transaction = setup_service_mocks()
    member = MagicMock()
    member.id = 123
    cleaning = MagicMock()
    cleaning.id = 456

    with (
        patch("services.participation_service.SessionLocal") as mock_session_local,
        patch("services.participation_service.ParticipationRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction

        add_participation(member.id, cleaning.id)

    mock_repository.return_value.add.assert_called_once_with(456, 123)


def test_revoke_participation():
    _, mock_transaction = setup_service_mocks()
    member = MagicMock()
    member.id = 123
    cleaning = MagicMock()
    cleaning.id = 456

    with (
        patch("services.participation_service.SessionLocal") as mock_session_local,
        patch("services.participation_service.ParticipationRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction

        revoke_participation(member.id, cleaning.id)

    mock_repository.return_value.remove.assert_called_once_with(456, 123)


def test_is_participating_member():
    _, mock_transaction = setup_service_mocks()
    member = MagicMock()
    member.id = 123
    cleaning = MagicMock()
    cleaning.id = 456

    with (
        patch("services.participation_service.SessionLocal") as mock_session_local,
        patch("services.participation_service.ParticipationRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction
        mock_repository.return_value.is_participating.return_value = True

        result = is_participating_member(member.id, cleaning.id)

    assert result is True
    mock_repository.return_value.is_participating.assert_called_once_with(456, 123)
