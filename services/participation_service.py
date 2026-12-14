from database.connection import SessionLocal
from database.models import Participation
from database.repositories.participations import ParticipationRepository


def get_participations_for_member(member_id: int):
    with SessionLocal.begin() as session:
        repository = ParticipationRepository(session)
        return repository.get_participations_by_member_id(member_id)

def add_participation(member_id: int, cleaning_id: int):
    with SessionLocal.begin() as session:
        repository = ParticipationRepository(session)
        repository.add(cleaning_id, member_id)


def revoke_participation(member_id: int, cleaning_id: int):
    with SessionLocal.begin() as session:
        repository = ParticipationRepository(session)
        repository.remove(cleaning_id, member_id)


def is_participating_member(member_id: int, cleaning_id: int):
    with SessionLocal.begin() as session:
        repository = ParticipationRepository(session)
        return repository.is_participating(cleaning_id, member_id)
