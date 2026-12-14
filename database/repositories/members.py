from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import Member, Participation, CleaningTask


class MemberRepository:

    def __init__(self, session: Session):
        self.session = session

    def get_by_telegram_id(self, telegram_id: int) -> Member | None:
        return self.session.scalar(
            select(Member).where(Member.telegram_id == telegram_id)
        )

    def get_all(self) -> list[Member]:
        return list(
            self.session.scalars(
                select(Member)
            ).all()
        )

    def add(
        self,
        telegram_id: int,
        first_name: str,
        last_name: str | None,
        username: str | None,
    ) -> Member:
        member = Member(
            telegram_id=telegram_id,
            first_name=first_name,
            last_name=last_name,
            username=username,
        )

        self.session.add(member)
        return member

    def get_all_for_cleaning_id(self, cleaning_id: int) -> list[Member]:
        return list(
            self.session.scalars(
                select(Member)
                .join(Participation, Participation.member_id == Member.id)
                .join(
                    CleaningTask,
                    CleaningTask.id == Participation.cleaning_task_id,
                )
                .where(CleaningTask.cleaning_id == cleaning_id)
                .distinct()
                .order_by(Member.first_name)
            ).all()
        )