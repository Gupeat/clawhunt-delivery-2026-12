"""Key interfaces of the dictionary & tag center, each guarded by one permission point."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .db import get_db
from .models import TaxonomyProposal, TaxonomyTerm, utcnow
from .schemas import (
    ImportInitIn,
    ImportInitOut,
    ProposalCreate,
    ProposalOut,
    ReviewIn,
    ReviewOut,
    TermCreate,
    TermOut,
    TermUpdate,
)
from .security import Permission, Principal, require

router = APIRouter(prefix="/api/v1/taxonomies", tags=["taxonomy"])


def _ensure_code_free(db: Session, org_id: uuid.UUID, code: str) -> None:
    exists = db.scalar(
        select(TaxonomyTerm.id).where(
            TaxonomyTerm.org_id == org_id,
            TaxonomyTerm.code == code,
            TaxonomyTerm.deleted_at.is_(None),
        )
    )
    if exists is not None:
        raise HTTPException(
            status_code=409, detail={"error": "code_exists", "code": code}
        )


def _get_term(db: Session, org_id: uuid.UUID, term_id: uuid.UUID) -> TaxonomyTerm:
    term = db.scalar(
        select(TaxonomyTerm).where(
            TaxonomyTerm.id == term_id,
            TaxonomyTerm.org_id == org_id,
            TaxonomyTerm.deleted_at.is_(None),
        )
    )
    if term is None:
        raise HTTPException(status_code=404, detail={"error": "term_not_found"})
    return term


def _new_term(org_id: uuid.UUID, created_by: str, payload: TermCreate) -> TaxonomyTerm:
    return TaxonomyTerm(
        org_id=org_id,
        created_by=created_by,
        **payload.model_dump(),
    )


# --- read -------------------------------------------------------------------
@router.get("", response_model=list[TermOut])
def list_terms(
    principal: Annotated[Principal, Depends(require(Permission.READ))],
    db: Annotated[Session, Depends(get_db)],
    kind: Annotated[str | None, Query(pattern="^(dict|tag)$")] = None,
    q: Annotated[str | None, Query(max_length=64)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[TaxonomyTerm]:
    stmt = select(TaxonomyTerm).where(
        TaxonomyTerm.org_id == principal.org_id,
        TaxonomyTerm.deleted_at.is_(None),
    )
    if kind:
        stmt = stmt.where(TaxonomyTerm.kind == kind)
    if q:
        stmt = stmt.where(TaxonomyTerm.name.ilike(f"%{q}%"))
    stmt = stmt.order_by(TaxonomyTerm.created_at.desc()).limit(limit).offset(offset)
    return list(db.scalars(stmt))


@router.get("/{term_id}", response_model=TermOut)
def get_term(
    term_id: uuid.UUID,
    principal: Annotated[Principal, Depends(require(Permission.READ))],
    db: Annotated[Session, Depends(get_db)],
) -> TaxonomyTerm:
    return _get_term(db, principal.org_id, term_id)


# --- propose ----------------------------------------------------------------
@router.post("/proposals", response_model=ProposalOut, status_code=201)
def create_proposal(
    payload: ProposalCreate,
    principal: Annotated[Principal, Depends(require(Permission.PROPOSE))],
    db: Annotated[Session, Depends(get_db)],
) -> TaxonomyProposal:
    proposal = TaxonomyProposal(
        org_id=principal.org_id,
        created_by=principal.user_id,
        **payload.model_dump(),
    )
    db.add(proposal)
    db.commit()
    db.refresh(proposal)
    return proposal


# --- review -----------------------------------------------------------------
@router.post("/proposals/{proposal_id}/review", response_model=ReviewOut)
def review_proposal(
    proposal_id: uuid.UUID,
    payload: ReviewIn,
    principal: Annotated[Principal, Depends(require(Permission.REVIEW))],
    db: Annotated[Session, Depends(get_db)],
) -> ReviewOut:
    proposal = db.scalar(
        select(TaxonomyProposal).where(
            TaxonomyProposal.id == proposal_id,
            TaxonomyProposal.org_id == principal.org_id,
            TaxonomyProposal.status == "pending",
            TaxonomyProposal.deleted_at.is_(None),
        )
    )
    if proposal is None:
        raise HTTPException(status_code=404, detail={"error": "pending_proposal_not_found"})

    term: TaxonomyTerm | None = None
    if payload.decision == "approve":
        _ensure_code_free(db, principal.org_id, proposal.term_code)
        term = _new_term(
            principal.org_id,
            principal.user_id,
            TermCreate(
                code=proposal.term_code,
                name=proposal.name,
                kind=proposal.kind,  # type: ignore[arg-type]
            ),
        )
        db.add(term)
    proposal.status = "approved" if payload.decision == "approve" else "rejected"
    proposal.decided_by = principal.user_id
    proposal.decided_at = utcnow()
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409, detail={"error": "code_exists", "code": proposal.term_code}
        ) from exc
    db.refresh(proposal)
    if term is not None:
        db.refresh(term)
    return ReviewOut(
        proposal=ProposalOut.model_validate(proposal),
        term=TermOut.model_validate(term) if term is not None else None,
    )


# --- write ------------------------------------------------------------------
@router.post("", response_model=TermOut, status_code=201)
def create_term(
    payload: TermCreate,
    principal: Annotated[Principal, Depends(require(Permission.WRITE))],
    db: Annotated[Session, Depends(get_db)],
) -> TaxonomyTerm:
    _ensure_code_free(db, principal.org_id, payload.code)
    term = _new_term(principal.org_id, principal.user_id, payload)
    db.add(term)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409, detail={"error": "code_exists", "code": payload.code}
        ) from exc
    db.refresh(term)
    return term


@router.patch("/{term_id}", response_model=TermOut)
def update_term(
    term_id: uuid.UUID,
    payload: TermUpdate,
    principal: Annotated[Principal, Depends(require(Permission.WRITE))],
    db: Annotated[Session, Depends(get_db)],
) -> TaxonomyTerm:
    term = _get_term(db, principal.org_id, term_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(term, field, value)
    db.commit()
    db.refresh(term)
    return term


@router.delete("/{term_id}", status_code=204)
def delete_term(
    term_id: uuid.UUID,
    principal: Annotated[Principal, Depends(require(Permission.WRITE))],
    db: Annotated[Session, Depends(get_db)],
):
    term = _get_term(db, principal.org_id, term_id)
    term.deleted_at = utcnow()
    db.commit()


# --- import_init ------------------------------------------------------------
@router.post("/import-init", response_model=ImportInitOut)
def import_init(
    payload: ImportInitIn,
    principal: Annotated[Principal, Depends(require(Permission.IMPORT_INIT))],
    db: Annotated[Session, Depends(get_db)],
) -> ImportInitOut:
    created = 0
    skipped_codes: list[str] = []
    for item in payload.terms:
        exists = db.scalar(
            select(TaxonomyTerm.id).where(
                TaxonomyTerm.org_id == principal.org_id,
                TaxonomyTerm.code == item.code,
                TaxonomyTerm.deleted_at.is_(None),
            )
        )
        if exists is not None:
            skipped_codes.append(item.code)
            continue
        db.add(_new_term(principal.org_id, principal.user_id, item))
        db.flush()  # keep in-batch duplicate codes visible to the next check
        created += 1
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409, detail={"error": "code_exists", "codes": skipped_codes}
        ) from exc
    return ImportInitOut(
        created=created, skipped=len(skipped_codes), skipped_codes=skipped_codes
    )
