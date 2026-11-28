from database.connection import engine
from database.models import Base


def initialize_database():
    # creates missing tables, but doesn't alter existing ones
    Base.metadata.create_all(engine)