"""
Database engine and session configuration for the MSME Health Card backend.

Uses SQLite for the POC. To switch to PostgreSQL in production, change
SQLALCHEMY_DATABASE_URL to something like:
    "postgresql://user:password@host:5432/msme_health"
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models.schema import Base

# ── Connection String ──────────────────────────────────────────
# POC: SQLite file stored alongside the backend code.
# Production: swap to PostgreSQL / Aurora — only this line needs to change.
SQLALCHEMY_DATABASE_URL = "sqlite:///msme_health.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    # SQLite requires check_same_thread=False for FastAPI's threaded access.
    # Remove this connect_arg when switching to PostgreSQL.
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """
    FastAPI dependency that yields a SQLAlchemy session.

    Usage:
        @app.get("/example")
        def read_example(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """
    Create all tables defined in schema.py.

    Call once at application startup (e.g. in main.py lifespan).
    """
    Base.metadata.create_all(bind=engine)
