from datetime import date, datetime

from database.models import Cleaning
from database.repositories.cleaning_tasks import CleaningTaskRepository


def make_cleaning(session):
    cleaning = Cleaning(start_date=date(2026, 12, 1), end_date=date(2026, 12, 7))
    session.add(cleaning)
    session.flush()
    return cleaning


def test_create_and_get_by_id(session):
    cleaning = make_cleaning(session)
    repo = CleaningTaskRepository(session)
    task = repo.create(cleaning.id, "Küche")
    assert task.id is not None
    assert task.cleaning_id == cleaning.id
    assert repo.get_by_id(task.id) == task


def test_get_by_id_missing(session):
    assert CleaningTaskRepository(session).get_by_id(999) is None


def test_get_all_for_cleaning_is_ordered_and_scoped(session):
    cleaning1 = make_cleaning(session)
    cleaning2 = make_cleaning(session)
    repo = CleaningTaskRepository(session)
    first = repo.create(cleaning1.id, "Boden")
    second = repo.create(cleaning1.id, "Küche")
    repo.create(cleaning2.id, "Klo")
    assert repo.get_all_for_cleaning(cleaning1.id) == [first, second]


def test_get_all_for_cleaning_empty(session):
    cleaning = make_cleaning(session)
    assert CleaningTaskRepository(session).get_all_for_cleaning(cleaning.id) == []


def test_complete_sets_timestamp_once(session):
    cleaning = make_cleaning(session)
    repo = CleaningTaskRepository(session)
    task = repo.create(cleaning.id, "Küche")
    assert repo.complete(task.id) is True
    assert isinstance(task.completed_at, datetime)
    completed_at = task.completed_at
    assert repo.complete(task.id) is False
    assert task.completed_at == completed_at


def test_complete_missing_task_returns_false(session):
    assert CleaningTaskRepository(session).complete(999) is False


def test_are_all_completed_requires_at_least_one_task(session):
    cleaning = make_cleaning(session)
    repo = CleaningTaskRepository(session)
    assert repo.are_all_completed(cleaning.id) is False
    task1 = repo.create(cleaning.id, "Küche")
    task2 = repo.create(cleaning.id, "Boden")
    assert repo.are_all_completed(cleaning.id) is False
    repo.complete(task1.id)
    assert repo.are_all_completed(cleaning.id) is False
    repo.complete(task2.id)
    assert repo.are_all_completed(cleaning.id) is True
