from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

from app.main import _effective_status
from app.models import Lease, Reservation, SpaceUnit, Tenant
from app.seed import add_unit


def test_maintenance_and_disabled_override_lease_and_hide_tenant(client):
    today = date.today()
    now = datetime.now(timezone.utc)
    lease = SimpleNamespace(
        status="active",
        start_date=today - timedelta(days=1),
        end_date=today + timedelta(days=10),
    )
    for lifecycle in ("maintenance", "disabled"):
        unit = SimpleNamespace(lifecycle_status=lifecycle)
        assert _effective_status(unit, lease, None, today=today, now=now) == (
            lifecycle,
            None,
            None,
        )

    with client.app.state.session_factory() as session:
        tenant = session.query(Tenant).first()
        for code in ("3F-A05", "3F-A06"):
            unit = session.query(SpaceUnit).filter_by(code=code).one()
            session.add(
                Lease(
                    id=__import__("uuid").uuid4(),
                    org_id=unit.org_id,
                    site_id=unit.site_id,
                    unit_id=unit.id,
                    tenant_id=tenant.id,
                    start_date=today - timedelta(days=1),
                    end_date=today + timedelta(days=10),
                    status="active",
                )
            )
        session.commit()

    payload = client.get(
        "/api/space/occupancy-map",
        params={"floor": "3F"},
        headers={"X-User-Type": "employee"},
    ).json()
    by_code = {u["code"]: u for u in payload["units"]}
    for code, lifecycle in (("3F-A05", "maintenance"), ("3F-A06", "disabled")):
        assert by_code[code]["status"] == lifecycle
        assert by_code[code]["tenant_short_name"] is None
        assert by_code[code]["lease_end_date"] is None


def test_soft_deleted_unit_is_excluded(client):
    with client.app.state.session_factory() as session:
        unit = add_unit(session, code="3F-Z99", x=1, y=1)
        unit.deleted_at = datetime.now(timezone.utc)
        session.commit()

    payload = client.get(
        "/api/space/occupancy-map",
        params={"floor": "3F"},
        headers={"X-User-Type": "employee"},
    ).json()
    assert "3F-Z99" not in {u["code"] for u in payload["units"]}


def test_expired_reservation_does_not_mark_reserved(client):
    with client.app.state.session_factory() as session:
        unit = add_unit(session, code="3F-Z98", x=2, y=2)
        session.flush()
        session.add(
            Reservation(
                id=__import__("uuid").uuid4(),
                org_id=unit.org_id,
                site_id=unit.site_id,
                unit_id=unit.id,
                status="active",
                expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
            )
        )
        session.commit()

    payload = client.get(
        "/api/space/occupancy-map",
        params={"floor": "3F"},
        headers={"X-User-Type": "employee"},
    ).json()
    by_code = {u["code"]: u for u in payload["units"]}
    assert by_code["3F-Z98"]["status"] == "vacant"
    assert by_code["3F-Z98"]["tenant_short_name"] is None
