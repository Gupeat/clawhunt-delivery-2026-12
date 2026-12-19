from __future__ import annotations

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.db import make_engine, make_session_factory
from app.main import create_app
from app.seed import seed_demo


def _test_database_url() -> str:
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        raise RuntimeError(
            "TEST_DATABASE_URL must be set to a PostgreSQL 16 URL, "
            "e.g. postgresql+psycopg://postgres@127.0.0.1:55432/rework_3235"
        )
    if not url.startswith("postgresql"):
        raise RuntimeError("TEST_DATABASE_URL must use PostgreSQL 16, not SQLite")
    return url


@pytest.fixture(scope="session")
def engine():
    url = _test_database_url()
    root = Path(__file__).resolve().parents[1]
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("script_location", str(root / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    command.upgrade(cfg, "head")
    eng = make_engine(url)
    yield eng
    eng.dispose()


@pytest.fixture()
def client(engine):
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "TRUNCATE TABLE reservations, leases, space_units, tenants "
            "RESTART IDENTITY CASCADE"
        )
    session_factory = make_session_factory(engine)
    with session_factory() as session:
        seed_demo(session)
    app = create_app(engine=engine, seed=False)
    with TestClient(app) as test_client:
        yield test_client
