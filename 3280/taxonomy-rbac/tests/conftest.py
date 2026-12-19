from __future__ import annotations

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.db import get_db
from app.main import app
from app.models import TaxonomyProposal, TaxonomyTerm
from app.security import DEMO_ORG_ID


def _test_database_url() -> str:
    url = (
        os.getenv("TAXONOMY_TEST_DATABASE_URL")
        or os.getenv("TEST_DATABASE_URL")
    )
    if not url:
        raise RuntimeError(
            "TAXONOMY_TEST_DATABASE_URL or TEST_DATABASE_URL must be set to a "
            "PostgreSQL 16 URL, e.g. postgresql+psycopg://postgres@127.0.0.1:55432/rework_3280"
        )
    if not url.startswith("postgresql"):
        raise RuntimeError("tests must use PostgreSQL 16, not SQLite")
    return url


@pytest.fixture(scope="session")
def engine():
    url = _test_database_url()
    root = Path(__file__).resolve().parents[1]
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("script_location", str(root / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    command.upgrade(cfg, "head")
    eng = create_engine(url, pool_pre_ping=True)
    yield eng
    eng.dispose()


@pytest.fixture()
def session_factory(engine):
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "TRUNCATE TABLE taxonomy_proposal, taxonomy_term RESTART IDENTITY CASCADE"
        )
    yield sessionmaker(bind=engine, expire_on_commit=False)


@pytest.fixture()
def client(session_factory):
    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def seeded(session_factory):
    """One live term + one pending proposal, all fake data."""
    with session_factory() as session:
        term = TaxonomyTerm(
            org_id=DEMO_ORG_ID,
            created_by="user-seed",
            code="member-tier",
            name="会员等级",
            kind="dict",
            description="虚构测试数据",
        )
        proposal = TaxonomyProposal(
            org_id=DEMO_ORG_ID,
            created_by="user-seed",
            term_code="industry-new",
            name="行业新标签",
            kind="tag",
            rationale="虚构提案",
        )
        session.add_all([term, proposal])
        session.commit()
        return {"term_id": str(term.id), "proposal_id": str(proposal.id)}


def count_terms(session_factory) -> int:
    with session_factory() as session:
        return session.scalar(select(func.count()).select_from(TaxonomyTerm)) or 0


def auth(role: str) -> dict[str, str]:
    return {"Authorization": f"Bearer tok-{role}"}
