# test_cleaning_functions.py
import pytest
from datetime import date
from unittest.mock import patch, MagicMock

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from cleaning import get_current_week, shift_cleaning, build_cleaning_message, build_cleaning_keyboard

# Mock-Objekt für die Datenbankfunktionen
mock_database = {
    "get_open_cleaning": MagicMock(return_value=None),
    "create_cleaning": MagicMock(return_value=1),
    "get_cleaning": MagicMock(return_value={"id": 1, "start_date": "2026-11-20", "end_date": "2026-11-26"}),
    "update_cleaning_dates": MagicMock(),
    "get_participants": MagicMock(return_value=[]),
    "is_participating": MagicMock(return_value=False),
}

# Mock-Objekt für Telegram-Button
mock_keyboard_button = MagicMock(spec=InlineKeyboardButton)
mock_keyboard_markup = MagicMock(spec=InlineKeyboardMarkup)

# Patch alle abhängigen Module
@pytest.fixture(autouse=True)
def mock_imports():
    with patch("database.get_open_cleaning", mock_database["get_open_cleaning"]), \
         patch("database.create_cleaning", mock_database["create_cleaning"]), \
         patch("database.get_cleaning", mock_database["get_cleaning"]), \
         patch("database.update_cleaning_dates", mock_database["update_cleaning_dates"]), \
         patch("database.get_participants", mock_database["get_participants"]), \
         patch("database.is_participating", mock_database["is_participating"]), \
         patch("telegram.InlineKeyboardButton", mock_keyboard_button), \
         patch("telegram.InlineKeyboardMarkup", mock_keyboard_markup):
        yield

# Test 1: get_current_week
def test_get_current_week():
    with patch("cleaning.date") as mock_date:
        mock_date.today.return_value = date(2026, 11, 20)
        # Keep date() constructor calls working normally while mocking date.today().
        mock_date.side_effect = lambda *args, **kwargs: date(*args, **kwargs)

        result = get_current_week()

        assert result == (date(2026, 11, 16), date(2026, 11, 22))

# Test 2: shift_cleaning
def test_shift_cleaning():
    cleaning_id = 1
    shift_cleaning(cleaning_id, 1)
    mock_database["update_cleaning_dates"].assert_called_once_with(
        cleaning_id,
        date(2026, 12, 7),  # 2026-11-20 + 7 Tage = 2026-12-07
        date(2026, 12, 13)
    )

# Test 3: build_cleaning_message
def test_build_cleaning_message_future():
    cleaning = {
        "start_date": "2026-12-01",
        "end_date": "2026-12-07"
    }
    message = build_cleaning_message(cleaning)
    assert "🧹 Nächste Reinigung" in message
    assert "2026-12-01 – 2026-12-07" in message
    assert "Noch niemand." in message

def test_build_cleaning_message_past():
    cleaning = {
        "start_date": "2026-11-10",
        "end_date": "2026-11-16"
    }
    message = build_cleaning_message(cleaning)
    assert "🧹 Aktuelle Reinigung" in message
    assert "2026-11-10 – 2026-11-16" in message
    assert "Noch niemand." in message

# Test 4: build_cleaning_keyboard
def test_build_cleaning_keyboard_participating():
    cleaning = {"id": 1}
    mock_database["is_participating"].return_value = True
    keyboard = build_cleaning_keyboard(cleaning, 123)
    assert "✅ Reinigung abschließen" in str(keyboard)
    assert "❌ Doch nicht mithelfen" in str(keyboard)

def test_build_cleaning_keyboard_not_participating():
    cleaning = {"id": 1}
    mock_database["is_participating"].return_value = False
    keyboard = build_cleaning_keyboard(cleaning, 123)
    assert "🙋 Mithelfen" in str(keyboard)