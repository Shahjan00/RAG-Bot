from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings


connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    if "conversations" in inspector.get_table_names():
        columns = {c["name"] for c in inspector.get_columns("conversations")}
        if "session_id" not in columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE conversations ADD COLUMN session_id VARCHAR"))