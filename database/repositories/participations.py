from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import Member, Participation


class ParticipationRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, task_id: int, member_id: int) -> None:
        if self.is_participating(task_id, member_id):
            return

        participation = Participation(
            cleaning_task_id=task_id,
            member_id=member_id,
        )
        self.session.add(participation)
        self.session.flush()

    def remove(self, task_id: int, member_id: int) -> None:
        participation = self.session.scalar(
            select(Participation).where(
                Participation.cleaning_task_id == task_id,
                Participation.member_id == member_id,
            )
        )

        if participation is not None:
            self.session.delete(participation)
            self.session.flush()

    def is_participating(self, task_id: int, member_id: int) -> bool:
        participation = self.session.scalar(
            select(Participation).where(
                Participation.cleaning_task_id == task_id,
                Participation.member_id == member_id,
            )
        )
        return participation is not None

    def get_members_by_cleaning_task(
        self,
        task_id: int,
    ) -> list[Member]:
        return list(
            self.session.scalars(
                select(Member)
                .join(Participation)
                .where(Participation.cleaning_task_id == task_id)
                .order_by(Member.first_name)
            ).all()
        )

    def get_participations_by_member_id(
        self,
        member_id: int,
    ) -> list[Participation]:
        return list(
            self.session.scalars(
                select(Participation)
                .where(Participation.member_id == member_id)
            ).all()
        )
