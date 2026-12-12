from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


UnitKind = Literal["space", "workstation"]
UnitStatus = Literal["vacant", "reserved", "leased", "expiring", "maintenance", "disabled"]


class Geometry(BaseModel):
    x: float = Field(description="Floor-plan X coordinate")
    y: float = Field(description="Floor-plan Y coordinate")
    width: float
    height: float


class UnitOut(BaseModel):
    id: str
    code: str
    floor: str
    kind: UnitKind
    status: UnitStatus
    # Top-level coordinates keep the payload convenient for canvas renderers;
    # geometry is the same floor-plan data in a nested shape.
    x: float
    y: float
    width: float
    height: float
    geometry: Geometry
    tenant_short_name: str | None = None
    lease_end_date: date | None = None
    reservation_expires_at: datetime | None = None


class Summary(BaseModel):
    total: int
    by_status: dict[str, int]


class OccupancyMapOut(BaseModel):
    floor: str
    site_id: str
    generated_at: datetime
    units: list[UnitOut]
    summary: Summary
    legend: dict[str, str]
