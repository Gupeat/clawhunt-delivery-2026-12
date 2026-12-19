from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from .config import DEMO_ORG_ID, DEMO_SITE_ID
from .models import Lease, Reservation, SpaceUnit, Tenant


def add_unit(
    session: Session,
    *,
    code: str,
    floor: str = "3F",
    kind: str = "workstation",
    lifecycle_status: str = "active",
    x: float,
    y: float,
    width: float = 80.0,
    height: float = 60.0,
) -> SpaceUnit:
    unit = SpaceUnit(
        id=uuid.uuid4(),
        org_id=DEMO_ORG_ID,
        site_id=DEMO_SITE_ID,
        floor=floor,
        code=code,
        kind=kind,
        plan_x=x,
        plan_y=y,
        plan_width=width,
        plan_height=height,
        lifecycle_status=lifecycle_status,
    )
    session.add(unit)
    return unit


def seed_demo(session: Session) -> None:
    """Idempotent fictional data for the demo and tests."""
    if session.query(SpaceUnit).count():
        return

    today = date.today()
    now = datetime.now(timezone.utc)
    org_id, site_id = DEMO_ORG_ID, DEMO_SITE_ID

    acme = Tenant(id=uuid.uuid4(), org_id=org_id, short_name="Acme", full_name="Acme Demo Ltd")
    beta = Tenant(id=uuid.uuid4(), org_id=org_id, short_name="Beta", full_name="Beta Demo Ltd")
    gamma = Tenant(id=uuid.uuid4(), org_id=org_id, short_name="Gamma", full_name="Gamma Demo Ltd")
    session.add_all([acme, beta, gamma])
    session.flush()

    a01 = add_unit(session, code="3F-A01", x=12, y=18)
    a02 = add_unit(session, code="3F-A02", x=104, y=18)
    a03 = add_unit(session, code="3F-A03", x=196, y=18)
    a04 = add_unit(session, code="3F-A04", x=288, y=18)
    a05 = add_unit(session, code="3F-A05", x=12, y=110, lifecycle_status="maintenance")
    a06 = add_unit(session, code="3F-A06", x=104, y=110, lifecycle_status="disabled")
    a07 = add_unit(session, code="3F-A07", kind="space", x=196, y=110, width=160, height=100)
    a08 = add_unit(session, code="3F-A08", kind="space", x=380, y=110, width=160, height=100)
    a09 = add_unit(session, code="3F-A09", x=12, y=200)
    a10 = add_unit(session, code="3F-A10", x=104, y=200)
    b01 = add_unit(session, code="4F-A01", floor="4F", x=12, y=18)
    session.flush()

    session.add_all(
        [
            Lease(
                id=uuid.uuid4(), org_id=org_id, site_id=site_id, unit_id=a01.id,
                tenant_id=acme.id, start_date=today - timedelta(days=30),
                end_date=today + timedelta(days=10), status="active",
            ),
            Lease(
                id=uuid.uuid4(), org_id=org_id, site_id=site_id, unit_id=a02.id,
                tenant_id=beta.id, start_date=today - timedelta(days=10),
                end_date=today + timedelta(days=120), status="active",
            ),
            Lease(
                id=uuid.uuid4(), org_id=org_id, site_id=site_id, unit_id=a07.id,
                tenant_id=gamma.id, start_date=today - timedelta(days=5),
                end_date=today + timedelta(days=20), status="active",
            ),
            Lease(
                id=uuid.uuid4(), org_id=org_id, site_id=site_id, unit_id=a08.id,
                tenant_id=acme.id, start_date=today - timedelta(days=1),
                end_date=today + timedelta(days=200), status="active",
            ),
            # Future lease: must not occupy the unit today.
            Lease(
                id=uuid.uuid4(), org_id=org_id, site_id=site_id, unit_id=a03.id,
                tenant_id=acme.id, start_date=today + timedelta(days=1),
                end_date=today + timedelta(days=40), status="active",
            ),
            # Exact 30-day boundary is expiring; +31 is leased.
            Lease(
                id=uuid.uuid4(), org_id=org_id, site_id=site_id, unit_id=a09.id,
                tenant_id=beta.id, start_date=today - timedelta(days=1),
                end_date=today + timedelta(days=30), status="active",
            ),
            Lease(
                id=uuid.uuid4(), org_id=org_id, site_id=site_id, unit_id=a10.id,
                tenant_id=gamma.id, start_date=today - timedelta(days=1),
                end_date=today + timedelta(days=31), status="active",
            ),
            Reservation(
                id=uuid.uuid4(), org_id=org_id, site_id=site_id, unit_id=a04.id,
                status="active", expires_at=now + timedelta(hours=2),
            ),
        ]
    )
    session.commit()
