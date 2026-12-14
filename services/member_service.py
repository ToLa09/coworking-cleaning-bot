from telegram import User

from database.connection import SessionLocal
from database.models import Member
from database.repositories.members import MemberRepository


def get_or_create_member(user: User) -> Member | None:
    with SessionLocal.begin() as session:
        repository = MemberRepository(session)

        member = repository.get_by_telegram_id(user.id)

        if member is None:
            member = repository.add(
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

def get_all_members_for_cleaning_task_id(cleaning_task_id: int) -> list[Member]:
    with SessionLocal.begin() as session:
        repository = MemberRepository(session)
        return repository.get_all_for_cleaning_id(cleaning_task_id)