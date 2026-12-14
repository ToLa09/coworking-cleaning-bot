from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database.models import CleaningTask


class CleaningTaskRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, task_id: int) -> CleaningTask | None:
        return self.session.get(CleaningTask, task_id)

    def get_all_for_cleaning(
        self,
        cleaning_id: int,
    ) -> list[CleaningTask]:
        return list(
            self.session.scalars(
                select(CleaningTask)
                .where(CleaningTask.cleaning_id == cleaning_id)
                .order_by(CleaningTask.id)
            ).all()
        )

    def create(self, cleaning_id: int, name: str) -> CleaningTask:
        task = CleaningTask(
            cleaning_id=cleaning_id,
            name=name,
        )
        self.session.add(task)
        self.session.flush()
        return task

    def complete(self, task_id: int) -> bool:
        task = self.get_by_id(task_id)

        if task is None or task.completed_at is not None:
            return False

        task.completed_at = datetime.now()
        self.session.flush()
        return True

    def are_all_completed(self, cleaning_id: int) -> bool:
        incomplete_count = self.session.scalar(
            select(func.count(CleaningTask.id)).where(
                CleaningTask.cleaning_id == cleaning_id,
                CleaningTask.completed_at.is_(None),
            )
        )

        total_count = self.session.scalar(
            select(func.count(CleaningTask.id)).where(
                CleaningTask.cleaning_id == cleaning_id
            )
        )

        return total_count > 0 and incomplete_count == 0
