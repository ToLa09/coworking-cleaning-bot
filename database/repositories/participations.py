from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from database.models import Participation, Member, Cleaning


class ParticipationRepository:

    def __init__(self, session: Session):
        self.session = session

    def add(self, cleaning_id: int, member_id: int) -> None:
        statement = (
            sqlite_insert(Participation)
            .values(
                cleaning_id=cleaning_id,
                member_id=member_id,
            )
            .on_conflict_do_nothing(
                index_elements=["cleaning_id", "member_id"]
            )
        )

        self.session.execute(statement)

    def remove(self, cleaning_id: int, member_id: int) -> None:
        participation = self.session.scalar(
            select(Participation).where(
                Participation.cleaning_id == cleaning_id,
                Participation.member_id == member_id,
            )
        )

        if participation is not None:
            self.session.delete(participation)

    def is_participating(self, cleaning_id: int, member_id: int) -> bool:
        statement = select(Participation.id).where(
            Participation.cleaning_id == cleaning_id,
            Participation.member_id == member_id,
        )

        return self.session.scalar(statement) is not None

    def get_by_cleaning(self, cleaning_id: int) -> list[Participation]:
        return list(
            self.session.scalars(
                select(Participation)
                .where(Participation.cleaning_id == cleaning_id)
                .order_by(Participation.created_at)
            ).all()
        )

    def get_members_by_cleaning(self, cleaning_id: int) -> list[Member]:
        statement = (
            select(Member)
            .join(Participation)
            .where(Participation.cleaning_id == cleaning_id)
            .order_by(Participation.created_at)
        )

        return list(self.session.scalars(statement).all())

    def get_participations_by_member_id(self, member_id: int, ):
        statement = (
            select(Participation)
            .join(Cleaning, Participation.cleaning_id == Cleaning.id)
            .where(Participation.member_id == member_id)
            .order_by(Participation.created_at.desc())
        )
        return list(self.session.scalars(statement).all())
