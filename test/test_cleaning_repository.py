from datetime import date

from database.models import Cleaning, CleaningStatus
from database.repositories.cleanings import CleaningRepository


def test_get_by_id(session):
    cleaning = Cleaning(start_date=date(2026, 12, 1), end_date=date(2026, 12, 7))
    session.add(cleaning)
    session.flush()
    assert CleaningRepository(session).get_by_id(cleaning.id) == cleaning


def test_get_by_id_not_found(session):
    assert CleaningRepository(session).get_by_id(999) is None


def test_get_open_returns_latest_open_cleaning(session):
    older = Cleaning(start_date=date(2026, 12, 1), end_date=date(2026, 12, 7))
    newer = Cleaning(start_date=date(2026, 12, 8), end_date=date(2026, 12, 14))
    completed = Cleaning(
        start_date=date(2026, 11, 24), end_date=date(2026, 11, 30),
        status=CleaningStatus.COMPLETED,
    )
    session.add_all([older, newer, completed])
    session.flush()
    assert CleaningRepository(session).get_open() == newer


def test_get_open_returns_none_if_no_open_cleaning(session):
    session.add(Cleaning(
        start_date=date(2026, 12, 1), end_date=date(2026, 12, 7),
        status=CleaningStatus.COMPLETED,
    ))
    session.flush()
    assert CleaningRepository(session).get_open() is None


def test_get_all_is_ordered_descending(session):
    cleanings = [
        Cleaning(start_date=date(2026, 12, 1), end_date=date(2026, 12, 7)),
        Cleaning(start_date=date(2026, 12, 8), end_date=date(2026, 12, 14)),
        Cleaning(start_date=date(2026, 12, 15), end_date=date(2026, 12, 21)),
    ]
    session.add_all(cleanings)
    session.flush()
    assert CleaningRepository(session).get_all() == list(reversed(cleanings))


def test_get_all_empty(session):
    assert CleaningRepository(session).get_all() == []


def test_create(session):
    start, end = date(2026, 12, 14), date(2026, 12, 20)
    cleaning = CleaningRepository(session).create(start, end)
    assert cleaning.id is not None
    assert (cleaning.start_date, cleaning.end_date) == (start, end)
    assert cleaning.status == CleaningStatus.OPEN


def test_complete_changes_open_cleaning_to_completed(session):
    cleaning = Cleaning(start_date=date(2026, 12, 1), end_date=date(2026, 12, 7))
    session.add(cleaning)
    session.flush()
    assert CleaningRepository(session).complete(cleaning.id) is True
    assert cleaning.status == CleaningStatus.COMPLETED


def test_complete_returns_false_for_missing_or_already_completed(session):
    repo = CleaningRepository(session)
    assert repo.complete(1234) is False
    cleaning = Cleaning(
        start_date=date(2026, 12, 1), end_date=date(2026, 12, 7),
        status=CleaningStatus.COMPLETED,
    )
    session.add(cleaning)
    session.flush()
    assert repo.complete(cleaning.id) is False


def test_update_dates(session):
    cleaning = Cleaning(start_date=date(2026, 12, 1), end_date=date(2026, 12, 7))
    session.add(cleaning)
    session.flush()
    new_start, new_end = date(2027, 1, 4), date(2027, 1, 10)
    assert CleaningRepository(session).update_dates(cleaning.id, new_start, new_end)
    assert (cleaning.start_date, cleaning.end_date) == (new_start, new_end)


def test_update_dates_missing_cleaning(session):
    assert CleaningRepository(session).update_dates(
        1234, date(2027, 1, 4), date(2027, 1, 10)
    ) is False
