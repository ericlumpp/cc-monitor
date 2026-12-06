import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

LOCAL_URL = "postgresql+psycopg://postgres:devpass@localhost:5432/ccmonitor"

# Neon hands out postgresql://... URLs; point them at the psycopg 3 driver.
url = os.environ.get("DATABASE_URL") or LOCAL_URL
url = url.replace("postgres://", "postgresql://", 1).replace("postgresql://", "postgresql+psycopg://", 1)

# pre_ping: Neon suspends idle compute, which drops pooled connections.
engine = create_engine(url, pool_pre_ping=True)
SessionLocal = sessionmaker(engine)


class Base(DeclarativeBase):
    pass


def get_db():
    with SessionLocal() as db:
        yield db
