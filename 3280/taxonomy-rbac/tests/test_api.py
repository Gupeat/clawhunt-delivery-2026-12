"""Behavioural checks behind the permission matrix: real writes, soft delete, workflow."""

import uuid

from sqlalchemy import select

from app.models import TaxonomyTerm
from app.security import DEMO_ORG_ID

from conftest import auth


def test_propose_review_approve_creates_term(client):
    propose = client.post(
        "/api/v1/taxonomies/proposals",
        json={"term_code": "workflow-tag", "name": "流程标签", "kind": "tag", "rationale": "虚构"},
        headers=auth("operations"),
    )
    assert propose.status_code == 201
    proposal = propose.json()
    assert proposal["status"] == "pending"

    review = client.post(
        f"/api/v1/taxonomies/proposals/{proposal['id']}/review",
        json={"decision": "approve"},
        headers=auth("knowledge_admin"),
    )
    assert review.status_code == 200
    body = review.json()
    assert body["proposal"]["status"] == "approved"
    assert body["proposal"]["decided_by"] == "user-knowledge_admin"
    assert body["term"]["code"] == "workflow-tag"

    codes = [t["code"] for t in client.get("/api/v1/taxonomies", headers=auth("employee")).json()]
    assert "workflow-tag" in codes


def test_review_reject_creates_nothing_and_closes_proposal(client, seeded):
    reject = client.post(
        f"/api/v1/taxonomies/proposals/{seeded['proposal_id']}/review",
        json={"decision": "reject", "note": "不符合命名规范"},
        headers=auth("knowledge_admin"),
    )
    assert reject.status_code == 200
    assert reject.json()["proposal"]["status"] == "rejected"
    assert reject.json()["term"] is None

    codes = [t["code"] for t in client.get("/api/v1/taxonomies", headers=auth("employee")).json()]
    assert "industry-new" not in codes

    second = client.post(
        f"/api/v1/taxonomies/proposals/{seeded['proposal_id']}/review",
        json={"decision": "approve"},
        headers=auth("knowledge_admin"),
    )
    assert second.status_code == 404


def test_soft_delete_removes_term_from_reads(client, seeded):
    deleted = client.delete(
        f"/api/v1/taxonomies/{seeded['term_id']}", headers=auth("operations_supervisor")
    )
    assert deleted.status_code == 204

    detail = client.get(f"/api/v1/taxonomies/{seeded['term_id']}", headers=auth("employee"))
    assert detail.status_code == 404

    codes = [t["code"] for t in client.get("/api/v1/taxonomies", headers=auth("employee")).json()]
    assert "member-tier" not in codes


def test_duplicate_code_conflicts(client, seeded):
    response = client.post(
        "/api/v1/taxonomies",
        json={"code": "member-tier", "name": "重复编码", "kind": "dict"},
        headers=auth("knowledge_admin"),
    )
    assert response.status_code == 409


def test_patch_only_updates_given_fields(client, seeded):
    response = client.patch(
        f"/api/v1/taxonomies/{seeded['term_id']}",
        json={"name": "会员等级（2026 版）"},
        headers=auth("knowledge_admin"),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "会员等级（2026 版）"
    assert body["description"] == "虚构测试数据"


def test_import_init_reports_created_and_skipped(client, seeded):
    response = client.post(
        "/api/v1/taxonomies/import-init",
        json={
            "terms": [
                {"code": "member-tier", "name": "已存在", "kind": "dict"},
                {"code": "brand-new", "name": "初始化导入项", "kind": "tag"},
            ]
        },
        headers=auth("system_admin"),
    )
    assert response.status_code == 200
    body = response.json()
    assert body == {"created": 1, "skipped": 1, "skipped_codes": ["member-tier"]}


def test_import_init_is_idempotent(client):
    body = {"terms": [{"code": "repeat-tag", "name": "重复导入", "kind": "tag"}]}
    first = client.post("/api/v1/taxonomies/import-init", json=body, headers=auth("system_admin"))
    second = client.post("/api/v1/taxonomies/import-init", json=body, headers=auth("system_admin"))
    assert first.status_code == 200
    assert first.json() == {"created": 1, "skipped": 0, "skipped_codes": []}
    assert second.status_code == 200
    assert second.json() == {"created": 0, "skipped": 1, "skipped_codes": ["repeat-tag"]}


def test_unauthenticated_write_is_401(client):
    response = client.post(
        "/api/v1/taxonomies",
        json={"code": "no-auth", "name": "未认证", "kind": "tag"},
    )
    assert response.status_code == 401


def test_header_spoof_does_not_escalate(client, seeded):
    response = client.post(
        "/api/v1/taxonomies",
        json={"code": "spoofed", "name": "伪造角色", "kind": "tag"},
        headers={**auth("employee"), "X-Role": "knowledge_admin", "X-Roles": "knowledge_admin"},
    )
    assert response.status_code == 403
    assert response.json()["detail"]["missing_permissions"] == ["taxonomy.write"]


def test_cross_org_term_is_invisible_and_unwritable(client, session_factory):
    other_org = uuid.uuid4()
    with session_factory() as session:
        term = TaxonomyTerm(
            org_id=other_org, created_by="other-org", code="other-org-term", name="别家数据", kind="dict"
        )
        session.add(term)
        session.commit()
        term_id = str(term.id)
    read = client.get(f"/api/v1/taxonomies/{term_id}", headers=auth("employee"))
    write = client.patch(
        f"/api/v1/taxonomies/{term_id}", json={"name": "越权改名"}, headers=auth("knowledge_admin")
    )
    assert read.status_code == 404
    assert write.status_code == 404
    with session_factory() as session:
        assert session.scalar(select(TaxonomyTerm.name).where(TaxonomyTerm.id == uuid.UUID(term_id))) == "别家数据"


def test_ac3_patch_leaves_target_untouched(client, seeded):
    before = client.get(f"/api/v1/taxonomies/{seeded['term_id']}", headers=auth("employee")).json()
    response = client.patch(
        f"/api/v1/taxonomies/{seeded['term_id']}", json={"name": "被拒绝的改名"}, headers=auth("employee")
    )
    after = client.get(f"/api/v1/taxonomies/{seeded['term_id']}", headers=auth("employee")).json()
    assert response.status_code == 403
    assert after["name"] == before["name"]
    assert after["updated_at"] == before["updated_at"]
