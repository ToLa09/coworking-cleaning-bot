
import pytest

from datetime import date

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database.models import (
    Base,
    Cleaning,
    CleaningStatus,
    Member,
    Participation,
)
from database.repositories.cleanings import CleaningRepository


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)

    Session = sessionmaker(bind=engine)
    with Session() as session:
        yield session

    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def repository(session):
    return CleaningRepository(session)


@pytest.fixture
def test_data(session):
    member1 = Member(
        telegram_id=123,
        first_name="Max",
        last_name="Mustermann",
    )
    member2 = Member(
        telegram_id=456,
        first_name="Lisa",
        last_name="Musterfrau",
    )

    cleaning1 = Cleaning(
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 7),
        status=CleaningStatus.COMPLETED,
    )
    cleaning2 = Cleaning(
        start_date=date(2026, 12, 8),
        end_date=date(2026, 12, 14),
        status=CleaningStatus.OPEN,
    )
    cleaning3 = Cleaning(
        start_date=date(2026, 12, 15),
        end_date=date(2026, 12, 21),
        status=CleaningStatus.OPEN,
    )

    session.add_all([member1, member2, cleaning1, cleaning2, cleaning3])
    session.flush()

    session.add_all([
        Participation(cleaning_id=cleaning1.id, member_id=member1.id),
        Participation(cleaning_id=cleaning1.id, member_id=member2.id),
        Participation(cleaning_id=cleaning2.id, member_id=member1.id),
    ])
    session.flush()

    return member1, member2, cleaning1, cleaning2, cleaning3


def test_get_by_id(repository, test_data):
    _, _, cleaning1, _, _ = test_data

    result = repository.get_by_id(cleaning1.id)

    assert result == cleaning1


def test_get_by_id_not_found(repository):
    assert repository.get_by_id(999) is None


def test_get_open(repository, test_data):
    _, _, _, _, cleaning3 = test_data

    result = repository.get_open()

    assert result == cleaning3


def test_get_open_none(repository, session):
    session.add(
        Cleaning(
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 7),
            status=CleaningStatus.COMPLETED,
        )
    )
    session.flush()

    assert repository.get_open() is None


def test_get_all(repository, test_data):
    _, _, cleaning1, cleaning2, cleaning3 = test_data

    result = repository.get_all()

    assert result == [cleaning3, cleaning2, cleaning1]


def test_get_all_empty(repository):
    assert repository.get_all() == []


def test_get_all_completed(repository, test_data):
    _, _, cleaning1, _, _ = test_data

    result = repository.get_all_completed()

    assert result == [cleaning1]


def test_get_all_completed_empty(repository):
    assert repository.get_all_completed() == []


def test_create(repository):
    start = date(2026, 12, 14)
    end = date(2026, 12, 20)

    result = repository.create(start, end)

    assert result.id is not None
    assert result.start_date == start
    assert result.end_date == end
    assert result.status == CleaningStatus.OPEN


def test_complete(repository, session, test_data):
    _, _, _, cleaning2, _ = test_data

    repository.complete(cleaning2.id)

    session.refresh(cleaning2)

    assert cleaning2.status == CleaningStatus.COMPLETED


def test_update_dates(repository, session, test_data):
    _, _, _, cleaning2, _ = test_data

    new_start = date(2027, 1, 4)
    new_end = date(2027, 1, 10)

    repository.update_dates(cleaning2.id, new_start, new_end)

    session.flush()
    session.refresh(cleaning2)

    assert cleaning2.start_date == new_start
    assert cleaning2.end_date == new_end


def test_get_statistics(repository, test_data):
    member1, member2, cleaning1, cleaning2, cleaning3 = test_data

    result = repository.get_statistics()

    assert len(result) == 4

    rows_cleaning1 = [row for row in result if row["id"] == cleaning1.id]
    rows_cleaning2 = [row for row in result if row["id"] == cleaning2.id]
    rows_cleaning3 = [row for row in result if row["id"] == cleaning3.id]

    assert len(rows_cleaning1) == 2
    assert len(rows_cleaning2) == 1
    assert len(rows_cleaning3) == 1

    assert {
        row["first_name"] for row in rows_cleaning1
    } == {"Max", "Lisa"}

    assert rows_cleaning2[0]["first_name"] == "Max"

    assert rows_cleaning3[0]["first_name"] is None
    assert rows_cleaning3[0]["last_name"] is None


def test_get_statistics_empty(repository):
    assert repository.get_statistics() == []
