
import pytest

from datetime import date

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database.models import Base, Member, Cleaning, Participation
from database.repositories.participations import ParticipationRepository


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
    return ParticipationRepository(session)


@pytest.fixture
def test_data(session):
    member1 = Member(telegram_id=123, first_name="Max")
    member2 = Member(telegram_id=456, first_name="Lisa")

    cleaning1 = Cleaning(
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 7),
    )
    cleaning2 = Cleaning(
        start_date=date(2026, 12, 8),
        end_date=date(2026, 12, 14),
    )

    session.add_all([member1, member2, cleaning1, cleaning2])
    session.flush()

    return member1, member2, cleaning1, cleaning2


def test_add(repository, session, test_data):
    member1, _, cleaning1, _ = test_data

    repository.add(cleaning1.id, member1.id)
    session.flush()

    result = session.query(Participation).all()

    assert len(result) == 1
    assert result[0].cleaning_id == cleaning1.id
    assert result[0].member_id == member1.id


def test_add_duplicate(repository, session, test_data):
    member1, _, cleaning1, _ = test_data

    repository.add(cleaning1.id, member1.id)
    repository.add(cleaning1.id, member1.id)
    session.flush()

    result = session.query(Participation).all()

    assert len(result) == 1


def test_remove(repository, session, test_data):
    member1, _, cleaning1, _ = test_data

    participation = Participation(
        cleaning_id=cleaning1.id,
        member_id=member1.id,
    )
    session.add(participation)
    session.flush()

    repository.remove(cleaning1.id, member1.id)
    session.flush()

    result = session.query(Participation).all()

    assert result == []


def test_remove_non_existing(repository, session, test_data):
    member1, _, cleaning1, _ = test_data

    # Darf keinen Fehler auslösen, wenn die Teilnahme nicht existiert.
    repository.remove(cleaning1.id, member1.id)


def test_is_participating_true(repository, session, test_data):
    member1, _, cleaning1, _ = test_data

    session.add(
        Participation(
            cleaning_id=cleaning1.id,
            member_id=member1.id,
        )
    )
    session.flush()

    assert repository.is_participating(cleaning1.id, member1.id) is True


def test_is_participating_false(repository, test_data):
    member1, _, cleaning1, _ = test_data

    assert repository.is_participating(cleaning1.id, member1.id) is False


def test_get_by_cleaning(repository, session, test_data):
    member1, member2, cleaning1, cleaning2 = test_data

    session.add_all([
        Participation(cleaning_id=cleaning1.id, member_id=member1.id),
        Participation(cleaning_id=cleaning1.id, member_id=member2.id),
        Participation(cleaning_id=cleaning2.id, member_id=member1.id),
    ])
    session.flush()

    result = repository.get_by_cleaning_task(cleaning1.id)

    assert len(result) == 2
    assert all(p.cleaning_id == cleaning1.id for p in result)
    assert {p.member_id for p in result} == {member1.id, member2.id}


def test_get_by_cleaning_empty(repository, test_data):
    _, _, cleaning1, _ = test_data

    result = repository.get_by_cleaning_task(cleaning1.id)

    assert result == []


def test_get_members_by_cleaning(repository, session, test_data):
    member1, member2, cleaning1, cleaning2 = test_data

    session.add_all([
        Participation(cleaning_id=cleaning1.id, member_id=member1.id),
        Participation(cleaning_id=cleaning1.id, member_id=member2.id),
        Participation(cleaning_id=cleaning2.id, member_id=member1.id),
    ])
    session.flush()

    result = repository.get_members_by_cleaning(cleaning1.id)

    assert len(result) == 2
    assert set(result) == {member1, member2}


def test_get_members_by_cleaning_empty(repository, test_data):
    _, _, cleaning1, _ = test_data

    result = repository.get_members_by_cleaning(cleaning1.id)

    assert result == []


def test_get_cleanings_by_member_id(repository, session, test_data):
    member1, member2, cleaning1, cleaning2 = test_data

    session.add_all([
        Participation(cleaning_id=cleaning1.id, member_id=member1.id),
        Participation(cleaning_id=cleaning2.id, member_id=member1.id),
        Participation(cleaning_id=cleaning1.id, member_id=member2.id),
    ])
    session.flush()

    result = repository.get_participations_by_member_id(member1.id)

    assert len(result) == 2
    assert all(p.member_id == member1.id for p in result)
    assert {p.cleaning_id for p in result} == {cleaning1.id, cleaning2.id}


def test_get_cleanings_by_member_id_empty(repository, test_data):
    member1, _, _, _ = test_data

    result = repository.get_participations_by_member_id(member1.id)

    assert result == []
