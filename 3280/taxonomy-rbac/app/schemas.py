"""Request / response models."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

CODE_PATTERN = r"^[a-z0-9][a-z0-9_.-]*$"
Kind = Literal["dict", "tag"]


class TermCreate(BaseModel):
    code: str = Field(min_length=1, max_length=64, pattern=CODE_PATTERN)
    name: str = Field(min_length=1, max_length=128)
    kind: Kind
    description: str | None = Field(default=None, max_length=1000)


class TermUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    kind: Kind | None = None
    description: str | None = Field(default=None, max_length=1000)


class TermOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    org_id: uuid.UUID
    site_id: uuid.UUID | None
    code: str
    name: str
    kind: Kind
    description: str | None
    created_at: datetime
    created_by: str
    updated_at: datetime
    deleted_at: datetime | None


class ProposalCreate(BaseModel):
    term_code: str = Field(min_length=1, max_length=64, pattern=CODE_PATTERN)
    name: str = Field(min_length=1, max_length=128)
    kind: Kind
    rationale: str | None = Field(default=None, max_length=2000)


class ProposalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    org_id: uuid.UUID
    site_id: uuid.UUID | None
    term_code: str
    name: str
    kind: Kind
    rationale: str | None
    status: str
    decided_by: str | None
    decided_at: datetime | None
    created_at: datetime
    created_by: str
    updated_at: datetime
    deleted_at: datetime | None


class ReviewIn(BaseModel):
    decision: Literal["approve", "reject"]
    note: str | None = Field(default=None, max_length=1000)


class ReviewOut(BaseModel):
    proposal: ProposalOut
    term: TermOut | None


class ImportInitIn(BaseModel):
    terms: list[TermCreate] = Field(min_length=1, max_length=200)


class ImportInitOut(BaseModel):
    created: int
    skipped: int
    skipped_codes: list[str]
