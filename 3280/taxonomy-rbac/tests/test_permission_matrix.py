"""Role x endpoint permission matrix.

56 cases (7 roles x 8 key endpoints) + AC3 (15 cases) + catalog/401 checks.
Expected outcomes are hardcoded here from the ticket, independently of
app.security.ROLE_PERMISSIONS, so a wrong grant cannot pass by construction.
"""

import pytest
from sqlalchemy import func, select

from app.models import TaxonomyTerm
from app.security import ROLE_PERMISSIONS, Permission, Role

from conftest import auth, count_terms

ROLE_NAMES = [role.value for role in Role]
ALL_ROLES = set(ROLE_NAMES)
PROPOSE_ROLES = {"operations", "member_manager", "opportunity_manager"}
REVIEW_ROLES = {"knowledge_admin"}
WRITE_ROLES = {"knowledge_admin", "operations_supervisor"}
IMPORT_ROLES = {"system_admin"}

TERM_BODY = {"code": "matrix-term", "name": "矩阵测试字典项", "kind": "dict"}
PROPOSAL_BODY = {
    "term_code": "matrix-tag",
    "name": "矩阵测试标签",
    "kind": "tag",
    "rationale": "虚构提案",
}
IMPORT_BODY = {"terms": [{"code": "import-a", "name": "导入项A", "kind": "tag"}]}
REVIEW_BODY = {"decision": "approve", "note": "通过"}

# method, path template, body, required permission, allowed roles, success status
CASES = [
    ("GET", "/api/v1/taxonomies", None, "taxonomy.read", ALL_ROLES, 200),
    ("GET", "/api/v1/taxonomies/{term_id}", None, "taxonomy.read", ALL_ROLES, 200),
    ("POST", "/api/v1/taxonomies/proposals", PROPOSAL_BODY, "taxonomy.propose", PROPOSE_ROLES, 201),
    ("POST", "/api/v1/taxonomies/proposals/{proposal_id}/review", REVIEW_BODY, "taxonomy.review", REVIEW_ROLES, 200),
    ("POST", "/api/v1/taxonomies", TERM_BODY, "taxonomy.write", WRITE_ROLES, 201),
    ("PATCH", "/api/v1/taxonomies/{term_id}", {"name": "改名后的字典项"}, "taxonomy.write", WRITE_ROLES, 200),
    ("DELETE", "/api/v1/taxonomies/{term_id}", None, "taxonomy.write", WRITE_ROLES, 204),
    ("POST", "/api/v1/taxonomies/import-init", IMPORT_BODY, "taxonomy.import_init", IMPORT_ROLES, 200),
]
CASE_IDS = [
    "read-list",
    "read-detail",
    "propose-create",
    "review-decide",
    "write-create",
    "write-update",
    "write-delete",
    "import-init",
]


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
@pytest.mark.parametrize("role", ROLE_NAMES)
def test_role_endpoint_matrix(client, seeded, role, case):
    method, path, body, permission, allowed_roles, success_status = case
    response = client.request(
        method, path.format(**seeded), json=body, headers=auth(role)
    )
    if role in allowed_roles:
        assert response.status_code == success_status, response.text
    else:
        assert response.status_code == 403, response.text
        detail = response.json()["detail"]
        assert detail["error"] == "forbidden"
        assert detail["missing_permissions"] == [permission]


def test_permission_catalog_covers_all_five_points():
    assert {permission.value for permission in Permission} == {
        "taxonomy.read",
        "taxonomy.propose",
        "taxonomy.review",
        "taxonomy.write",
        "taxonomy.import_init",
    }
    granted = {p for perms in ROLE_PERMISSIONS.values() for p in perms}
    assert granted == set(Permission)


def test_role_grants_match_ticket():
    spec = {
        "employee": {"taxonomy.read"},
        "operations": {"taxonomy.read", "taxonomy.propose"},
        "member_manager": {"taxonomy.read", "taxonomy.propose"},
        "opportunity_manager": {"taxonomy.read", "taxonomy.propose"},
        "knowledge_admin": {"taxonomy.read", "taxonomy.review", "taxonomy.write"},
        "operations_supervisor": {"taxonomy.read", "taxonomy.write"},
        "system_admin": {"taxonomy.read", "taxonomy.import_init"},
    }
    assert {role.value for role in ROLE_PERMISSIONS} == set(spec)
    for role_name, expected in spec.items():
        actual = {p.value for p in ROLE_PERMISSIONS[Role(role_name)]}
        assert actual == expected, f"{role_name}: {actual}"


WRITE_ENDPOINTS = [
    ("POST", "/api/v1/taxonomies", {"code": "denied-term", "name": "被拒绝", "kind": "tag"}),
    ("PATCH", "/api/v1/taxonomies/{term_id}", {"name": "被拒绝的改名"}),
    ("DELETE", "/api/v1/taxonomies/{term_id}", None),
]


@pytest.mark.parametrize(
    "case", WRITE_ENDPOINTS, ids=["POST", "PATCH", "DELETE"]
)
@pytest.mark.parametrize("role", sorted(ALL_ROLES - WRITE_ROLES))
def test_ac3_role_without_write_permission_gets_403(client, seeded, session_factory, role, case):
    method, path, body = case
    before = count_terms(session_factory)
    response = client.request(
        method, path.format(**seeded), json=body, headers=auth(role)
    )
    assert response.status_code == 403
    assert response.json()["detail"]["missing_permissions"] == ["taxonomy.write"]
    assert count_terms(session_factory) == before, "denied write must not mutate"


@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Bearer not-a-token"}],
    ids=["missing-credentials", "invalid-token"],
)
def test_unauthenticated_read_is_401(client, headers):
    response = client.get("/api/v1/taxonomies", headers=headers)
    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "unauthenticated"
