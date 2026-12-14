from datetime import timedelta

from config import CLEANING_INTERVAL_WEEKS, CLEANING_TASKS
from database.connection import SessionLocal
from database.models import CleaningStatus
from database.repositories.cleaning_tasks import CleaningTaskRepository
from database.repositories.cleanings import CleaningRepository
from database.repositories.participations import ParticipationRepository


def ensure_tasks_for_cleaning(cleaning_id: int) -> None:
    with SessionLocal.begin() as session:
        repository = CleaningTaskRepository(session)
        existing_tasks = repository.get_all_for_cleaning(cleaning_id)
        existing_names = {task.name for task in existing_tasks}

        for name in CLEANING_TASKS:
            if name not in existing_names:
                repository.create(cleaning_id, name)


def get_tasks_for_cleaning(cleaning_id: int):
    with SessionLocal() as session:
        repository = CleaningTaskRepository(session)
        return repository.get_all_for_cleaning(cleaning_id)


def get_task_participants(task_id: int):
    with SessionLocal() as session:
        repository = ParticipationRepository(session)
        return repository.get_members_by_cleaning_task(task_id)


def add_task_participation(task_id: int, member_id: int) -> None:
    with SessionLocal.begin() as session:
        repository = ParticipationRepository(session)
        repository.add(task_id, member_id)


def revoke_task_participation(task_id: int, member_id: int) -> None:
    with SessionLocal.begin() as session:
        repository = ParticipationRepository(session)
        repository.remove(task_id, member_id)


def is_participating_in_task(task_id: int, member_id: int) -> bool:
    with SessionLocal.begin() as session:
        repository = ParticipationRepository(session)
        return repository.is_participating(task_id, member_id)


def complete_task(task_id: int) -> tuple[bool, bool]:
    with SessionLocal.begin() as session:
        task_repository = CleaningTaskRepository(session)
        cleaning_repository = CleaningRepository(session)

        task = task_repository.get_by_id(task_id)

        if task is None or task.completed_at is not None:
            return False, False

        cleaning_id = task.cleaning_id

        task_repository.complete(task_id)

        if not task_repository.are_all_completed(cleaning_id):
            return True, False

        cleaning = cleaning_repository.get_by_id(cleaning_id)

        if cleaning is None or cleaning.status != CleaningStatus.OPEN:
            return False, False

        start_date = cleaning.start_date
        end_date = cleaning.end_date

        if not cleaning_repository.complete(cleaning_id):
            return False, False

        interval = int(CLEANING_INTERVAL_WEEKS)

        cleaning_repository.create(
            start_date=start_date + timedelta(weeks=interval),
            end_date=end_date + timedelta(weeks=interval),
        )

        return True, True
