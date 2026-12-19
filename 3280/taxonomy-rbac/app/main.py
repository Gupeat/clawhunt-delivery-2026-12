"""FastAPI entrypoint."""

from __future__ import annotations

from fastapi import FastAPI

from .routes import router

app = FastAPI(title="Taxonomy RBAC (project 3280)", version="1.0.0")
app.include_router(router)


@app.get("/healthz", tags=["ops"])
def healthz() -> dict[str, str]:
    return {"status": "ok"}
