"""FastAPI entrypoint."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .db import Base, engine
from .routes import router


@asynccontextmanager
async def lifespan(_: FastAPI):
    # ponytail: create_all is the dev/test path; production uses Alembic (see README).
    if os.environ.get("TAXONOMY_AUTO_CREATE", "1") == "1":
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Taxonomy RBAC (project 3280)", version="1.0.0", lifespan=lifespan)
app.include_router(router)


@app.get("/healthz", tags=["ops"])
def healthz() -> dict[str, str]:
    return {"status": "ok"}
