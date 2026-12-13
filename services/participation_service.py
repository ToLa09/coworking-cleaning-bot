from database.connection import SessionLocal
from database.models import Participation
from database.repositories.participations import ParticipationRepository


def get_cleanings_for_member(member):
    with SessionLocal.begin() as session:
        repository = ParticipationRepository(session)
        return repository.get_cleanings_by_member_id(member)

def add_participation(member, cleaning):
    with SessionLocal.begin() as session:
        repository = ParticipationRepository(session)
        repository.add(cleaning.id, member.id)

def revoke_participation(member, cleaning):
    with SessionLocal.begin() as session:
        repository = ParticipationRepository(session)
        repository.remove(member.id, cleaning.id)

def is_participating_member(member, cleaning):
    with SessionLocal.begin() as session:
        repository = ParticipationRepository(session)
        return repository.is_participating(cleaning.id, member.id)
