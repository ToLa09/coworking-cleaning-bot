
from dataclasses import dataclass, field
from datetime import date, datetime

from database.connection import SessionLocal
from database.models import CleaningStatus
from database.repositories.statistics import StatisticsRepository


@dataclass
class TaskStatistics:
    name: str
    completed_at: datetime | None
    participants: list[str] = field(default_factory=list)


@dataclass
class CleaningStatistics:
    start_date: date
    end_date: date
    status: CleaningStatus
    tasks: list[TaskStatistics] = field(default_factory=list)


@dataclass
class MemberTaskStatistics:
    start_date: date
    end_date: date
    cleaning_status: CleaningStatus
    task_name: str
    completed_at: datetime | None


def get_cleaning_statistics() -> list[CleaningStatistics]:
    with SessionLocal.begin() as session:
        repository = StatisticsRepository(session)
        rows = repository.get_cleaning_rows()

        cleanings = {}

        for row in rows:
            cleaning_id = row[0]

            if cleaning_id not in cleanings:
                cleanings[cleaning_id] = CleaningStatistics(
                    start_date=row[1],
                    end_date=row[2],
                    status=row[3],
                )

            task_id = row[4]

            if task_id is None:
                continue

            cleaning = cleanings[cleaning_id]

            task = next(
                (
                    task for task in cleaning.tasks
                    if task.name == row[5]
                ),
                None,
            )

            if task is None:
                task = TaskStatistics(
                    name=row[5],
                    completed_at=row[6],
                )
                cleaning.tasks.append(task)

            if row[7] is not None:
                name = row[7]
                if row[8]:
                    name += f" {row[8]}"

                if name not in task.participants:
                    task.participants.append(name)

        return list(cleanings.values())


def get_member_task_statistics(
    member_id: int,
) -> list[MemberTaskStatistics]:
    with SessionLocal.begin() as session:
        repository = StatisticsRepository(session)
        rows = repository.get_member_task_rows(member_id)

        return [
            MemberTaskStatistics(
                start_date=row[0],
                end_date=row[1],
                cleaning_status=row[2],
                task_name=row[3],
                completed_at=row[4],
            )
            for row in rows
        ]
