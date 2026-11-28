"""Database setup: SQLAlchemy engine, session factory and Base class."""
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Read settings from backend/.env (never hardcode config)
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./evaluation.db")

# check_same_thread=False is needed for SQLite when FastAPI uses multiple threads
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def get_db():
    """FastAPI dependency: give each request its own DB session, then close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
