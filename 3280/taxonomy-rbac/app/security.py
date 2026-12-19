"""Identity stub (S2-IAM seam) + the taxonomy permission catalog.

This is the single place where the real S2-IAM token introspection plugs in:
replace `get_principal` and keep the `Principal` shape (user_id, org_id, roles).
The 7 roles / 5 permissions below are the whole authorization model - there is
no implicit role hierarchy, so a role only ever gets the grants listed here.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from typing import Annotated

from fastapi import Depends, Header, HTTPException


class Role(str, Enum):
    EMPLOYEE = "employee"                       # all staff
    OPERATIONS = "operations"                   # operations
    MEMBER_MANAGER = "member_manager"           # member manager
    OPPORTUNITY_MANAGER = "opportunity_manager" # opportunity manager
    KNOWLEDGE_ADMIN = "knowledge_admin"         # knowledge administrator
    OPERATIONS_SUPERVISOR = "operations_supervisor"  # operations supervisor
    SYSTEM_ADMIN = "system_admin"               # system administrator


class Permission(str, Enum):
    READ = "taxonomy.read"
    PROPOSE = "taxonomy.propose"
    REVIEW = "taxonomy.review"
    WRITE = "taxonomy.write"
    IMPORT_INIT = "taxonomy.import_init"


# Least privilege, exactly the grants stated by the ticket.
ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.EMPLOYEE: frozenset({Permission.READ}),
    Role.OPERATIONS: frozenset({Permission.READ, Permission.PROPOSE}),
    Role.MEMBER_MANAGER: frozenset({Permission.READ, Permission.PROPOSE}),
    Role.OPPORTUNITY_MANAGER: frozenset({Permission.READ, Permission.PROPOSE}),
    Role.KNOWLEDGE_ADMIN: frozenset({Permission.READ, Permission.REVIEW, Permission.WRITE}),
    Role.OPERATIONS_SUPERVISOR: frozenset({Permission.READ, Permission.WRITE}),
    Role.SYSTEM_ADMIN: frozenset({Permission.READ, Permission.IMPORT_INIT}),
}


@dataclass(frozen=True, slots=True)
class Principal:
    user_id: str
    org_id: uuid.UUID
    roles: frozenset[Role]

    def permissions(self) -> frozenset[Permission]:
        granted: set[Permission] = set()
        for role in self.roles:
            granted |= ROLE_PERMISSIONS.get(role, frozenset())
        return frozenset(granted)

    def has(self, permission: Permission) -> bool:
        return permission in self.permissions()


DEMO_ORG_ID = uuid.UUID("11111111-1111-4111-8111-111111111111")


def _principal(role: Role) -> Principal:
    return Principal(
        user_id=f"user-{role.value}", org_id=DEMO_ORG_ID, roles=frozenset({role})
    )


# ponytail: fake local tokens, not secrets; swap get_principal for S2-IAM introspection in prod.
MOCK_PRINCIPALS: dict[str, Principal] = {
    f"tok-{role.value}": _principal(role) for role in Role
}


def get_principal(authorization: Annotated[str | None, Header()] = None) -> Principal:
    raw = authorization or ""
    token = raw[7:].strip() if raw[:7].lower() == "bearer " else ""
    principal = MOCK_PRINCIPALS.get(token)
    if principal is None:
        raise HTTPException(
            status_code=401,
            detail={"error": "unauthenticated"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    return principal


def require(*required: Permission) -> Callable[..., Principal]:
    """Dependency factory: 403 before the endpoint body runs, so denials never mutate."""

    def dependency(
        principal: Annotated[Principal, Depends(get_principal)],
    ) -> Principal:
        missing = [p.value for p in required if not principal.has(p)]
        if missing:
            raise HTTPException(
                status_code=403,
                detail={
                    "error": "forbidden",
                    "required_permissions": [p.value for p in required],
                    "missing_permissions": missing,
                    "roles": sorted(r.value for r in principal.roles),
                },
            )
        return principal

    return dependency
