import os

# Never touch the dev database from tests (no taxonomy.db file is created).
os.environ["TAXONOMY_AUTO_CREATE"] = "0"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.models import TaxonomyProposal, TaxonomyTerm
from app.security import DEMO_ORG_ID


@pytest.fixture()
def session_factory():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, expire_on_commit=False)
    engine.dispose()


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
