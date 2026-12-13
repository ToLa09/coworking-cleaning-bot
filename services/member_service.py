from telegram import User

from database.connection import SessionLocal
from database.models import Member, Cleaning
from database.repositories.members import MemberRepository


def get_or_create_member(user: User) -> Member | None:
    with SessionLocal.begin() as session:
        repository = MemberRepository(session)

        member = repository.get_by_telegram_id(user.id)

        if member is None:
            repository.add(
                telegram_id=user.id,
                first_name=user.first_name,
                last_name=user.last_name,
                username=user.username,
            )

        return member

def get_all_members() -> list[Member]:
    with SessionLocal.begin() as session:
        repository = MemberRepository(session)
        members = repository.get_all()
        return members

def get_all_members_for_cleaning(cleaning: Cleaning) -> list[Member]:
    with SessionLocal.begin() as session:
        repository = MemberRepository(session)
        members = repository.get_all_for_cleaning(cleaning)
        return members