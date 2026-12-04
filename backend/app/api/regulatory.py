"""Regulatory intelligence and admin review routes."""

from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.agents.regulatory_agent.agent import (
    detect_rule_conflicts,
    run_scheduled_regulatory_check,
    scan_regulatory_source,
)
from app.database.session import get_db
from app.models.regulatory import (
    ActivityLog,
    RegulatoryDocument,
    RegulatorySource,
    TariffRule,
)
from app.schemas import (
    ActivityLogSchema,
    AdminRuleReviewRequest,
    RegulatoryDocumentSchema,
    RegulatorySourceCreate,
    RegulatorySourceSchema,
    TariffRuleSchema,
)

router = APIRouter(tags=["Regulatory & Admin"])


@router.get("/regulatory/sources", response_model=List[RegulatorySourceSchema])
def list_sources(db: Session = Depends(get_db)):
    return db.query(RegulatorySource).order_by(RegulatorySource.created_at.asc()).all()


@router.post("/admin/sources", response_model=RegulatorySourceSchema)
def create_source(payload: RegulatorySourceCreate, db: Session = Depends(get_db)):
    src = RegulatorySource(
        name=payload.name,
        authority=payload.authority,
        disco_scope=payload.disco_scope,
        utility_type=payload.utility_type,
        source_url=payload.source_url,
        source_format=payload.source_format,
        monitoring_enabled=payload.monitoring_enabled,
        status="active" if payload.monitoring_enabled else "paused",
        notes=payload.notes,
    )
    db.add(src)
    db.add(
        ActivityLog(
            actor="admin_reviewer",
            action="added_regulatory_source",
            entity_type="regulatory_source",
            details={"name": payload.name, "url": payload.source_url},
        )
    )
    db.commit()
    db.refresh(src)
    return src


@router.post("/admin/sources/{source_id}/scan")
def trigger_source_scan(source_id: str, db: Session = Depends(get_db)):
    src = db.query(RegulatorySource).filter(RegulatorySource.id == source_id).first()
    if not src:
        raise HTTPException(status_code=404, detail="Regulatory source not found.")
    return scan_regulatory_source(db, src)


@router.post("/admin/sources/scan-all")
def trigger_all_sources_scan(db: Session = Depends(get_db)):
    results = run_scheduled_regulatory_check(db)
    return {"scanned": len(results), "results": results}


@router.get("/regulatory/documents", response_model=List[RegulatoryDocumentSchema])
def list_documents(db: Session = Depends(get_db)):
    return (
        db.query(RegulatoryDocument)
        .order_by(RegulatoryDocument.collected_at.desc())
        .all()
    )


@router.get("/regulatory/rules", response_model=List[TariffRuleSchema])
def list_tariff_rules(
    verification_status: str | None = None,
    disco: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(TariffRule).options(joinedload(TariffRule.slabs))
    if verification_status:
        query = query.filter(TariffRule.verification_status == verification_status)
    if disco:
        query = query.filter(TariffRule.disco == disco.upper())
    return query.order_by(TariffRule.effective_from.desc(), TariffRule.version.desc()).all()


@router.post("/admin/rules/{rule_id}/review", response_model=TariffRuleSchema)
def review_tariff_rule(
    rule_id: str,
    payload: AdminRuleReviewRequest,
    db: Session = Depends(get_db),
):
    rule = (
        db.query(TariffRule)
        .options(joinedload(TariffRule.slabs))
        .filter(TariffRule.id == rule_id)
        .first()
    )
    if not rule:
        raise HTTPException(status_code=404, detail="Tariff rule not found.")

    if payload.decision == "approve":
        conflicts = detect_rule_conflicts(db, rule)
        if conflicts and not payload.notes:
            raise HTTPException(
                status_code=409,
                detail="Conflict detected with active verified rule: "
                + "; ".join(conflicts)
                + " Provide resolution notes to supersede or confirm.",
            )
        rule.verification_status = "verified"
        rule.lifecycle_status = "effective"
        if payload.notes:
            rule.conflict_notes = f"Resolved & Approved: {payload.notes}"
    elif payload.decision == "reject":
        rule.verification_status = "rejected"
        rule.lifecycle_status = "superseded"
        if payload.notes:
            rule.conflict_notes = f"Rejected: {payload.notes}"
    elif payload.decision == "mark_conflicted":
        rule.verification_status = "conflicted"
        if payload.notes:
            rule.conflict_notes = payload.notes

    rule.reviewed_by = payload.reviewer_name
    rule.reviewed_at = datetime.now(timezone.utc)

    db.add(
        ActivityLog(
            actor=payload.reviewer_name,
            action=f"rule_review_{payload.decision}",
            entity_type="tariff_rule",
            entity_id=rule.id,
            details={"rule_code": rule.rule_code, "notes": payload.notes},
        )
    )
    db.commit()
    db.refresh(rule)
    return rule


@router.get("/admin/activity", response_model=List[ActivityLogSchema])
def list_activity_logs(limit: int = 50, db: Session = Depends(get_db)):
    return (
        db.query(ActivityLog)
        .order_by(ActivityLog.created_at.desc())
        .limit(min(limit, 200))
        .all()
    )
