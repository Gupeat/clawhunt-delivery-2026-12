from __future__ import annotations


EMPLOYEE = {"X-User-Type": "employee"}


def _units(client, floor="3F"):
    response = client.get(
        "/api/space/occupancy-map",
        params={"floor": floor},
        headers=EMPLOYEE,
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_expiring_workstation_and_floor_plan_coordinates(client):
    payload = _units(client)
    units = {unit["code"]: unit for unit in payload["units"]}

    # AC 1: a workstation whose lease ends within 30 days is expiring.
    assert units["3F-A01"]["status"] == "expiring"
    assert units["3F-A01"]["lease_end_date"] is not None

    # AC 2: every unit carries persisted floor-plan coordinates.
    assert payload["units"]
    for unit in payload["units"]:
        assert isinstance(unit["x"], (int, float))
        assert isinstance(unit["y"], (int, float))
        assert unit["geometry"]["x"] == unit["x"]
        assert unit["geometry"]["y"] == unit["y"]
        assert unit["geometry"]["width"] == unit["width"]
        assert unit["geometry"]["height"] == unit["height"]
        assert unit["width"] > 0
        assert unit["height"] > 0

    # The response is render-ready: tenant short name only on leased/expiring units.
    assert units["3F-A02"]["status"] == "leased"
    assert units["3F-A02"]["tenant_short_name"] == "Beta"
    assert units["3F-A03"]["status"] == "vacant"
    assert units["3F-A03"]["tenant_short_name"] is None


def test_all_six_statuses_and_summary(client):
    payload = _units(client)
    by_code = {unit["code"]: unit["status"] for unit in payload["units"]}
    assert by_code["3F-A03"] == "vacant"
    assert by_code["3F-A04"] == "reserved"
    assert by_code["3F-A02"] == "leased"
    assert by_code["3F-A01"] == "expiring"
    assert by_code["3F-A05"] == "maintenance"
    assert by_code["3F-A06"] == "disabled"
    assert payload["summary"]["total"] == len(payload["units"])
    assert payload["summary"]["by_status"] == {
        "vacant": 1,
        "reserved": 1,
        "leased": 3,
        "expiring": 3,
        "maintenance": 1,
        "disabled": 1,
    }
    assert sum(payload["summary"]["by_status"].values()) == payload["summary"]["total"]


def test_future_lease_does_not_occupy_unit(client):
    by_code = {unit["code"]: unit for unit in _units(client)["units"]}
    assert by_code["3F-A03"]["status"] == "vacant"
    assert by_code["3F-A03"]["tenant_short_name"] is None


def test_expiring_boundary_is_thirty_days(client):
    by_code = {unit["code"]: unit for unit in _units(client)["units"]}
    assert by_code["3F-A09"]["status"] == "expiring"   # exactly +30
    assert by_code["3F-A10"]["status"] == "leased"     # +31


def test_empty_floor_returns_empty_list(client):
    payload = _units(client, "99F")
    assert payload["units"] == []
    assert payload["summary"]["total"] == 0
    assert sum(payload["summary"]["by_status"].values()) == 0


def test_units_are_code_ordered(client):
    codes = [unit["code"] for unit in _units(client)["units"]]
    assert codes == sorted(codes)


def test_site_scope_is_enforced(client):
    response = client.get(
        "/api/space/occupancy-map",
        params={"floor": "3F"},
        headers={**EMPLOYEE, "X-Site-Id": "44444444-4444-4444-8444-444444444444"},
    )
    assert response.status_code == 200
    assert response.json()["units"] == []


def test_invalid_user_id_returns_400(client):
    response = client.get(
        "/api/space/occupancy-map",
        params={"floor": "3F"},
        headers={**EMPLOYEE, "X-User-Id": "not-a-uuid"},
    )
    assert response.status_code == 400


def test_member_identity_returns_403(client):
    # AC 3: a member (non-employee) cannot read the employee floor map.
    response = client.get(
        "/api/space/occupancy-map",
        params={"floor": "3F"},
        headers={"X-User-Type": "member"},
    )
    assert response.status_code == 403


def test_missing_identity_returns_401(client):
    response = client.get("/api/space/occupancy-map", params={"floor": "3F"})
    assert response.status_code == 401


def test_floor_filter_returns_only_requested_floor(client):
    payload = _units(client, "4F")
    assert {unit["code"] for unit in payload["units"]} == {"4F-A01"}
    assert all(unit["floor"] == "4F" for unit in payload["units"])


def test_org_scope_is_enforced(client):
    response = client.get(
        "/api/space/occupancy-map",
        params={"floor": "3F"},
        headers={**EMPLOYEE, "X-Org-Id": "33333333-3333-4333-8333-333333333333"},
    )
    assert response.status_code == 200
    assert response.json()["units"] == []
