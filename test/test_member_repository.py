
import pytest

from datetime import date

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database.models import Base, Member, Cleaning, Participation
from database.repositories.members import MemberRepository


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
    return MemberRepository(session)


def test_get_by_telegram_id(repository, session):
    member = Member(
        telegram_id=123,
        first_name="Max",
        last_name="Mustermann",
        username="max",
    )
    session.add(member)
    session.flush()

    result = repository.get_by_telegram_id(123)

    assert result == member


def test_get_by_telegram_id_not_found(repository):
    result = repository.get_by_telegram_id(999)

    assert result is None


def test_get_all(repository, session):
    member1 = Member(telegram_id=123, first_name="Max")
    member2 = Member(telegram_id=456, first_name="Lisa")

    session.add_all([member1, member2])
    session.flush()

    result = repository.get_all()

    assert len(result) == 2
    assert member1 in result
    assert member2 in result


def test_get_all_empty(repository):
    result = repository.get_all()

    assert result == []


def test_add(repository, session):
    result = repository.add(
        telegram_id=123,
        first_name="Max",
        last_name="Mustermann",
        username="max",
    )

    session.flush()

    assert result.id is not None
    assert result.telegram_id == 123
    assert result.first_name == "Max"
    assert result.last_name == "Mustermann"
    assert result.username == "max"


def test_get_all_for_cleaning(repository, session):
    member1 = Member(telegram_id=123, first_name="Max")
    member2 = Member(telegram_id=456, first_name="Lisa")
    member3 = Member(telegram_id=789, first_name="Tom")

    cleaning1 = Cleaning(
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 7),
    )
    cleaning2 = Cleaning(
        start_date=date(2026, 12, 8),
        end_date=date(2026, 12, 14),
    )

    session.add_all([member1, member2, member3, cleaning1, cleaning2])
    session.flush()

    session.add_all([
        Participation(cleaning_id=cleaning1.id, member_id=member1.id),
        Participation(cleaning_id=cleaning1.id, member_id=member2.id),
        Participation(cleaning_id=cleaning2.id, member_id=member3.id),
    ])
    session.flush()

    result = repository.get_all_for_cleaning_id(cleaning1.id)

    assert len(result) == 2
    assert member1 in result
    assert member2 in result
    assert member3 not in result


def test_get_all_for_cleaning_without_participants(repository, session):
    cleaning = Cleaning(
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 7),
    )
    session.add(cleaning)
    session.flush()

    result = repository.get_all_for_cleaning_id(cleaning.id)

    assert result == []
