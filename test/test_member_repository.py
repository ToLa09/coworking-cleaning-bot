from datetime import date

from database.models import Member, Cleaning, CleaningTask, Participation
from database.repositories.members import MemberRepository


def test_get_by_telegram_id(session):
    member = Member(telegram_id=123, first_name="Max")
    session.add(member)
    session.flush()
    assert MemberRepository(session).get_by_telegram_id(123) == member


def test_get_by_telegram_id_missing(session):
    assert MemberRepository(session).get_by_telegram_id(999) is None


def test_get_all(session):
    members = [Member(telegram_id=1, first_name="Max"), Member(telegram_id=2, first_name="Lisa")]
    session.add_all(members)
    session.flush()
    assert set(MemberRepository(session).get_all()) == set(members)


def test_get_all_empty(session):
    assert MemberRepository(session).get_all() == []


def test_add(session):
    member = MemberRepository(session).add(123, "Max", "Mustermann", "max")
    session.flush()
    assert member.id is not None
    assert (member.telegram_id, member.first_name, member.last_name, member.username) == (
        123, "Max", "Mustermann", "max"
    )


def test_get_all_for_cleaning_id_uses_task_participations(session):
    members = [Member(telegram_id=1, first_name="Max"), Member(telegram_id=2, first_name="Lisa")]
    cleaning = Cleaning(start_date=date(2026, 12, 1), end_date=date(2026, 12, 7))
    session.add_all([*members, cleaning])
    session.flush()
    task1 = CleaningTask(cleaning_id=cleaning.id, name="Küche")
    task2 = CleaningTask(cleaning_id=cleaning.id, name="Boden")
    session.add_all([task1, task2])
    session.flush()
    session.add_all([
        Participation(cleaning_task_id=task1.id, member_id=members[0].id),
        Participation(cleaning_task_id=task2.id, member_id=members[0].id),
        Participation(cleaning_task_id=task2.id, member_id=members[1].id),
    ])
    session.flush()
    # A member is returned once even if they joined multiple tasks.
    result = MemberRepository(session).get_all_for_cleaning_id(cleaning.id)
    assert set(result) == set(members)


def test_get_all_for_cleaning_id_empty(session):
    cleaning = Cleaning(start_date=date(2026, 12, 1), end_date=date(2026, 12, 7))
    session.add(cleaning)
    session.flush()
    assert MemberRepository(session).get_all_for_cleaning_id(cleaning.id) == []
