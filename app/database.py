import os
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

url = os.getenv("DATABASE_URL", "sqlite:///./clinic.db")
# Render gives postgres:// style URLs; tell SQLAlchemy to use psycopg 3
for prefix in ("postgres://", "postgresql://"):
    if url.startswith(prefix):
        url = url.replace(prefix, "postgresql+psycopg://", 1)

args = {"check_same_thread": False} if url.startswith("sqlite") else {}
engine = create_engine(url, connect_args=args, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    with SessionLocal() as db:
        yield db
