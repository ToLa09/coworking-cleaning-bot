
from unittest.mock import MagicMock, patch

from services.member_service import (
    get_or_create_member,
    get_all_members,
    get_all_members_for_cleaning_id,
)


def setup_service_mocks():
    """Erstellt einen Mock für die Session und das Repository."""
    mock_session = MagicMock()
    mock_transaction = MagicMock()
    mock_transaction.__enter__.return_value = mock_session
    mock_transaction.__exit__.return_value = False

    return mock_session, mock_transaction


def test_get_or_create_member_existing():
    mock_session, mock_transaction = setup_service_mocks()
    mock_user = MagicMock()
    mock_user.id = 123
    expected_member = MagicMock()

    with (
        patch("services.member_service.SessionLocal") as mock_session_local,
        patch("services.member_service.MemberRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction
        mock_repository.return_value.get_by_telegram_id.return_value = expected_member

        result = get_or_create_member(mock_user)

    assert result == expected_member
    mock_repository.return_value.get_by_telegram_id.assert_called_once_with(123)
    mock_repository.return_value.add.assert_not_called()


def test_get_or_create_member_new():
    mock_session, mock_transaction = setup_service_mocks()
    mock_user = MagicMock()
    mock_user.id = 123
    mock_user.first_name = "Max"
    mock_user.last_name = "Mustermann"
    mock_user.username = "max"

    expected_member = MagicMock()

    with (
        patch("services.member_service.SessionLocal") as mock_session_local,
        patch("services.member_service.MemberRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction
        mock_repository.return_value.get_by_telegram_id.return_value = None
        mock_repository.return_value.add.return_value = expected_member

        result = get_or_create_member(mock_user)

    mock_repository.return_value.add.assert_called_once_with(
        telegram_id=123,
        first_name="Max",
        last_name="Mustermann",
        username="max",
    )
    assert result == expected_member


def test_get_all_members():
    _, mock_transaction = setup_service_mocks()
    expected_members = [MagicMock(), MagicMock()]

    with (
        patch("services.member_service.SessionLocal") as mock_session_local,
        patch("services.member_service.MemberRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction
        mock_repository.return_value.get_all.return_value = expected_members

        result = get_all_members()

    assert result == expected_members
    mock_repository.return_value.get_all.assert_called_once_with()


def test_get_all_members_for_cleaning():
    _, mock_transaction = setup_service_mocks()
    cleaning_id = 42
    expected_members = [MagicMock(), MagicMock()]

    with (
        patch("services.member_service.SessionLocal") as mock_session_local,
        patch("services.member_service.MemberRepository") as mock_repository,
    ):
        mock_session_local.begin.return_value = mock_transaction
        mock_repository.return_value.get_all_for_cleaning_id.return_value = expected_members

        # Aktuelle Service-Signatur nimmt ein Cleaning-Objekt entgegen.
        cleaning = MagicMock()
        cleaning.id = cleaning_id

        result = get_all_members_for_cleaning_id(cleaning)

    assert result == expected_members
    mock_repository.return_value.get_all_for_cleaning_id.assert_called_once_with(cleaning)
