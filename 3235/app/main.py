from __future__ import annotations

import os
from datetime import date, datetime, timedelta, timezone

from fastapi import Depends, FastAPI, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import Principal, current_principal
from .config import STATUS_VALUES
from .db import make_engine, make_session_factory
from .models import Lease, Reservation, SpaceUnit, Tenant
from .schemas import Geometry, OccupancyMapOut, Summary, UnitOut
from .seed import seed_demo


def get_session(request: Request):
    SessionLocal = request.app.state.session_factory
    with SessionLocal() as session:
        yield session


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _effective_status(
    unit: SpaceUnit,
    lease: Lease | None,
    reservation: Reservation | None,
    *,
    today: date,
    now: datetime,
) -> tuple[str, Lease | None, Reservation | None]:
    if unit.lifecycle_status == "disabled":
        return "disabled", None, None
    if unit.lifecycle_status == "maintenance":
        return "maintenance", None, None
    if (
        lease is not None
        and lease.status == "active"
        and lease.start_date <= today <= lease.end_date
    ):
        end = lease.end_date
        if end <= today + timedelta(days=30):
            return "expiring", lease, None
        return "leased", lease, None
    if reservation is not None and reservation.status == "active" and _as_utc(reservation.expires_at) > now:
        return "reserved", None, reservation
    return "vacant", None, None


def create_app(*, engine=None, seed: bool = False) -> FastAPI:
    if engine is None:
        database_url = os.getenv(
            "DATABASE_URL", "postgresql+psycopg://postgres@127.0.0.1:5432/occupancy"
        )
        engine = make_engine(database_url)
    session_factory = make_session_factory(engine)

    if seed:
        with session_factory() as session:
            seed_demo(session)

    app = FastAPI(
        title="Member Space Occupancy Map",
        version="1.0.0",
        description="Employee-only floor occupancy map for one site.",
    )
    app.state.engine = engine
    app.state.session_factory = session_factory

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/space/occupancy-map", response_model=OccupancyMapOut)
    def occupancy_map(
        floor: str = Query(..., min_length=1, max_length=20, description="Floor label, e.g. 3F"),
        principal: Principal = Depends(current_principal),
        session: Session = Depends(get_session),
    ):
        today = date.today()
        now = datetime.now(timezone.utc)

        units = session.scalars(
            select(SpaceUnit).where(
                SpaceUnit.org_id == principal.org_id,
                SpaceUnit.site_id == principal.site_id,
                SpaceUnit.floor == floor,
                SpaceUnit.deleted_at.is_(None),
            ).order_by(SpaceUnit.code)
        ).all()
        unit_ids = [u.id for u in units]

        leases = session.scalars(
            select(Lease).where(
                Lease.org_id == principal.org_id,
                Lease.site_id == principal.site_id,
                Lease.unit_id.in_(unit_ids),
                Lease.status == "active",
                Lease.start_date <= today,
            )
        ).all() if unit_ids else []
        lease_by_unit: dict = {}
        for lease in leases:
            current = lease_by_unit.get(lease.unit_id)
            if current is None or lease.end_date > current.end_date:
                lease_by_unit[lease.unit_id] = lease

        reservations = session.scalars(
            select(Reservation).where(
                Reservation.org_id == principal.org_id,
                Reservation.site_id == principal.site_id,
                Reservation.unit_id.in_(unit_ids),
                Reservation.status == "active",
            )
        ).all() if unit_ids else []
        reservation_by_unit: dict = {}
        for reservation in reservations:
            current = reservation_by_unit.get(reservation.unit_id)
            if current is None or reservation.expires_at > current.expires_at:
                reservation_by_unit[reservation.unit_id] = reservation

        tenant_ids = {lease.tenant_id for lease in leases}
        tenants = session.scalars(
            select(Tenant).where(
                Tenant.id.in_(tenant_ids),
                Tenant.org_id == principal.org_id,
            )
        ).all() if tenant_ids else []
        tenant_by_id = {t.id: t for t in tenants}

        out: list[UnitOut] = []
        counts = {status: 0 for status in STATUS_VALUES}
        for unit in units:
            lease = lease_by_unit.get(unit.id)
            reservation = reservation_by_unit.get(unit.id)
            effective, active_lease, active_reservation = _effective_status(
                unit, lease, reservation, today=today, now=now
            )
            counts[effective] += 1
            tenant_short_name = None
            lease_end_date = None
            if active_lease is not None:
                tenant = tenant_by_id.get(active_lease.tenant_id)
                tenant_short_name = tenant.short_name if tenant else None
                lease_end_date = active_lease.end_date
            out.append(
                UnitOut(
                    id=str(unit.id),
                    code=unit.code,
                    floor=unit.floor,
                    kind=unit.kind,
                    status=effective,
                    x=unit.plan_x,
                    y=unit.plan_y,
                    width=unit.plan_width,
                    height=unit.plan_height,
                    geometry=Geometry(
                        x=unit.plan_x, y=unit.plan_y,
                        width=unit.plan_width, height=unit.plan_height,
                    ),
                    tenant_short_name=tenant_short_name,
                    lease_end_date=lease_end_date,
                    reservation_expires_at=(
                        _as_utc(active_reservation.expires_at) if active_reservation else None
                    ),
                )
            )

        return OccupancyMapOut(
            floor=floor,
            site_id=str(principal.site_id),
            generated_at=now,
            units=out,
            summary=Summary(total=len(out), by_status=counts),
            legend={
                "vacant": "空置",
                "reserved": "预留",
                "leased": "已租",
                "expiring": "30 天内到期",
                "maintenance": "维修",
                "disabled": "停用",
            },
        )

    return app


app = create_app(seed=os.getenv("DEMO_SEED", "0") == "1")
