from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import Cleaning, CleaningTask, Member, Participation


class StatisticsRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_cleaning_rows(self):
        statement = (
            select(
                Cleaning.id,
                Cleaning.start_date,
                Cleaning.end_date,
                Cleaning.status,
                CleaningTask.id,
                CleaningTask.name,
                CleaningTask.completed_at,
                Member.first_name,
                Member.last_name,
            )
            .outerjoin(
                CleaningTask,
                CleaningTask.cleaning_id == Cleaning.id,
            )
            .outerjoin(
                Participation,
                Participation.cleaning_task_id == CleaningTask.id,
            )
            .outerjoin(
                Member,
                Member.id == Participation.member_id,
            )
            .order_by(
                Cleaning.start_date.desc(),
                CleaningTask.id,
                Member.first_name,
            )
        )

        return self.session.execute(statement).all()

    def get_member_task_rows(self, member_id: int):
        statement = (
            select(
                Cleaning.start_date,
                Cleaning.end_date,
                Cleaning.status,
                CleaningTask.name,
                CleaningTask.completed_at,
            )
            .join(
                CleaningTask,
                CleaningTask.cleaning_id == Cleaning.id,
            )
            .join(
                Participation,
                Participation.cleaning_task_id == CleaningTask.id,
            )
            .where(Participation.member_id == member_id)
            .order_by(Cleaning.start_date.desc())
        )

        return self.session.execute(statement).all()