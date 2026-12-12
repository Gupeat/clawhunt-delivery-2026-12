from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Header, HTTPException, status

from .config import DEMO_ORG_ID, DEMO_SITE_ID


@dataclass(frozen=True)
class Principal:
    """Minimal mock of the S2-IAM principal.

    S2-IAM is a separate work order. Until it is integrated, identity and
    data scope are supplied by trusted headers. The production dependency
    must validate a signed token/session instead.
    """

    user_type: str
    org_id: uuid.UUID
    site_id: uuid.UUID
    user_id: uuid.UUID | None = None


def _parse_uuid(value: str | None, fallback: uuid.UUID) -> uuid.UUID:
    if not value:
        return fallback
    try:
        return uuid.UUID(value)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="invalid scope header") from exc


def _parse_user_id(value: str | None) -> uuid.UUID | None:
    if not value:
        return None
    try:
        return uuid.UUID(value)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="invalid user header") from exc


def current_principal(
    x_user_type: Annotated[str | None, Header(alias="X-User-Type")] = None,
    x_org_id: Annotated[str | None, Header(alias="X-Org-Id")] = None,
    x_site_id: Annotated[str | None, Header(alias="X-Site-Id")] = None,
    x_user_id: Annotated[str | None, Header(alias="X-User-Id")] = None,
) -> Principal:
    if not x_user_type:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="identity required",
        )
    if x_user_type != "employee":
        # Members can use member-facing features, not the employee floor map.
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="employees only",
        )
    return Principal(
        user_type="employee",
        org_id=_parse_uuid(x_org_id, DEMO_ORG_ID),
        site_id=_parse_uuid(x_site_id, DEMO_SITE_ID),
        user_id=_parse_user_id(x_user_id),
    )
