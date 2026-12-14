
from datetime import datetime

from config import CLEANING_TASKS
from database.connection import SessionLocal
from database.models import CleaningTask
from database.repositories.cleaning_task_repository import CleaningTaskRepository
from database.repositories.participation_repository import ParticipationRepository
from services.cleaning_service import complete_and_restart_cleaning


def ensure_tasks_for_cleaning(cleaning_id: int) -> None:
    with SessionLocal.begin() as session:
        repository = CleaningTaskRepository(session)
        existing_tasks = repository.get_all_for_cleaning(cleaning_id)
        existing_names = {task.name for task in existing_tasks}

        for name in CLEANING_TASKS:
            if name not in existing_names:
                repository.create(cleaning_id, name)


def get_tasks_for_cleaning(cleaning_id: int) -> list[CleaningTask]:
    with SessionLocal.begin() as session:
        repository = CleaningTaskRepository(session)
        return repository.get_all_for_cleaning(cleaning_id)


def get_task_participants(task_id: int):
    with SessionLocal.begin() as session:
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
        repository = CleaningTaskRepository(session)
        task = repository.get_by_id(task_id)

        if task is None or task.completed_at is not None:
            return False, False

        cleaning_id = task.cleaning_id
        repository.complete(task_id)

        all_completed = repository.are_all_completed(cleaning_id)

    if all_completed:
        new_cleaning_id = complete_and_restart_cleaning(cleaning_id)
        return True, new_cleaning_id is not None

    return True, False
