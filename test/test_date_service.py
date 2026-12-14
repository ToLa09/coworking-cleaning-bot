from datetime import date
from unittest.mock import patch

from services.date_service import get_current_week


def test_get_current_week():
    with patch("services.date_service.date") as mock_date:
        mock_date.today.return_value = date(2026, 11, 20)
        # Keep date() constructor calls working normally while mocking date.today().
        mock_date.side_effect = lambda *args, **kwargs: date(*args, **kwargs)

        result = get_current_week()

        assert result == (date(2026, 11, 16), date(2026, 11, 22))