import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

_db_url = os.environ.get("DATABASE_URL", settings.DATABASE_URL)

# Guard against a pasted duplicated prefix such as
# "DATABASE_URL=postgresql://..." ending up inside the value itself.
if "=" in _db_url and not _db_url.startswith(("sqlite://", "postgresql://", "postgres://", "mysql://")):
    _db_url = _db_url.split("=", 1)[1].strip()
_db_url = _db_url.strip().strip('"').strip("'")

# SQLite needs different connect args
_connect_args = {}
_kwargs: dict = {}
if _db_url.startswith("sqlite"):
    from sqlalchemy.pool import StaticPool
    _connect_args = {"check_same_thread": False}
    _kwargs = {"poolclass": StaticPool}
else:
    _kwargs = {"pool_pre_ping": True, "pool_recycle": 300, "pool_size": 10, "max_overflow": 20}

engine = create_engine(_db_url, connect_args=_connect_args, **_kwargs)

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
