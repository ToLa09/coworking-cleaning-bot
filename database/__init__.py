from database.connection import engine
from database.models import Base
from database.repositories.members import MemberRepository
from database.repositories.cleanings import CleaningRepository
from database.repositories.participations import ParticipationRepository


def initialize_database():
    # creates missing tables, but doesn't alter existing ones
    Base.metadata.create_all(engine)