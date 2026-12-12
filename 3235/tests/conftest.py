from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.db import make_engine, make_session_factory
from app.main import create_app
from app.models import Base
from app.seed import seed_demo


@pytest.fixture()
def client():
    engine = make_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = make_session_factory(engine)
    with session_factory() as session:
        seed_demo(session)
    app = create_app(engine=engine, seed=False)
    with TestClient(app) as test_client:
        yield test_client
