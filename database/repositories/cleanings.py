from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import Cleaning, CleaningStatus, Member, Participation


class CleaningRepository:

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, cleaning_id: int) -> Cleaning | None:
        return self.session.get(Cleaning, cleaning_id)

    def get_open(self) -> Cleaning | None:
        return self.session.scalar(
            select(Cleaning)
            .where(Cleaning.status == CleaningStatus.OPEN)
            .order_by(Cleaning.start_date.desc())
            .limit(1)
        )

    def get_all(self) -> list[Cleaning]:
        return list(
            self.session.scalars(
                select(Cleaning).order_by(Cleaning.start_date.desc())
            ).all()
        )

    def get_all_completed(self) -> list[Cleaning]:
        return list(
            self.session.scalars(
                select(Cleaning)
                .where(Cleaning.status == CleaningStatus.COMPLETED)
                .order_by(Cleaning.start_date.desc())
            ).all()
        )

    def create(self, start_date: date, end_date: date) -> Cleaning:
        cleaning = Cleaning(
            start_date=start_date,
            end_date=end_date,
        )

        self.session.add(cleaning)
        self.session.flush()

        return cleaning

    def complete(self, cleaning_id: int) -> bool:
        cleaning = self.session.get(Cleaning, cleaning_id)

        if cleaning is None:
            return False

        cleaning.status = CleaningStatus.COMPLETED
        self.session.flush()
        return True

    def update_dates(
            self,
            cleaning_id: int,
            start_date: date,
            end_date: date,
    ) -> bool:
        cleaning = self.session.get(Cleaning, cleaning_id)

        if cleaning is None:
            return False

        cleaning.start_date = start_date
        cleaning.end_date = end_date
        return True

    def get_statistics(self):
        statement = (
            select(
                Cleaning.id,
                Cleaning.start_date,
                Cleaning.end_date,
                Cleaning.status,
                Member.first_name,
                Member.last_name,
            )
            .outerjoin(Participation, Participation.cleaning_id == Cleaning.id)
            .outerjoin(Member, Participation.member_id == Member.id)
            .order_by(Cleaning.start_date.desc())
        )

        return self.session.execute(statement).mappings().all()
