from datetime import date

from database.models import Member, Cleaning, CleaningTask, Participation
from database.repositories.participations import ParticipationRepository


def setup_data(session):
    member1 = Member(telegram_id=1, first_name="Max")
    member2 = Member(telegram_id=2, first_name="Lisa")
    cleaning = Cleaning(start_date=date(2026, 12, 1), end_date=date(2026, 12, 7))
    session.add_all([member1, member2, cleaning])
    session.flush()
    task1 = CleaningTask(cleaning_id=cleaning.id, name="Küche")
    task2 = CleaningTask(cleaning_id=cleaning.id, name="Boden")
    session.add_all([task1, task2])
    session.flush()
    return member1, member2, cleaning, task1, task2


def test_add_and_is_participating(session):
    member, _, _, task, _ = setup_data(session)
    repo = ParticipationRepository(session)
    repo.add(task.id, member.id)
    assert repo.is_participating(task.id, member.id) is True
    assert len(session.query(Participation).all()) == 1


def test_add_duplicate_is_idempotent(session):
    member, _, _, task, _ = setup_data(session)
    repo = ParticipationRepository(session)
    repo.add(task.id, member.id)
    repo.add(task.id, member.id)
    assert len(session.query(Participation).all()) == 1


def test_remove(session):
    member, _, _, task, _ = setup_data(session)
    repo = ParticipationRepository(session)
    repo.add(task.id, member.id)
    repo.remove(task.id, member.id)
    assert repo.is_participating(task.id, member.id) is False


def test_remove_missing_is_noop(session):
    member, _, _, task, _ = setup_data(session)
    ParticipationRepository(session).remove(task.id, member.id)


def test_is_participating_false(session):
    member, _, _, task, _ = setup_data(session)
    assert ParticipationRepository(session).is_participating(task.id, member.id) is False


def test_get_members_by_cleaning_task_sorted_by_first_name(session):
    member1, member2, _, task, _ = setup_data(session)
    repo = ParticipationRepository(session)
    repo.add(task.id, member1.id)
    repo.add(task.id, member2.id)
    assert repo.get_members_by_cleaning_task(task.id) == [member2, member1]


def test_get_members_by_cleaning_task_empty(session):
    _, _, _, task, _ = setup_data(session)
    assert ParticipationRepository(session).get_members_by_cleaning_task(task.id) == []


def test_get_participations_by_member_id(session):
    member, _, _, task1, task2 = setup_data(session)
    repo = ParticipationRepository(session)
    repo.add(task1.id, member.id)
    repo.add(task2.id, member.id)
    result = repo.get_participations_by_member_id(member.id)
    assert len(result) == 2
    assert {item.cleaning_task_id for item in result} == {task1.id, task2.id}


def test_get_participations_by_member_id_empty(session):
    member, _, _, _, _ = setup_data(session)
    assert ParticipationRepository(session).get_participations_by_member_id(member.id) == []
