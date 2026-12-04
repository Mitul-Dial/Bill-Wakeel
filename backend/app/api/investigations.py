"""Bill upload, investigation execution, history, complaint editing, and PDF evidence export routes."""

from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload

from app.agents.investigation_agent.agent import run_bill_investigation
from app.core.config import get_settings
from app.core.security import compute_sha256, mask_reference_number, validate_upload_file
from app.database.session import get_db
from app.document_processing.demo_bills import DEMO_BILL_SCENARIOS
from app.document_processing.extractor import extract_bill_document
from app.models.investigation import (
    BillUpload,
    CalculationTrace,
    ComplaintDraft,
    Investigation,
)
from app.models.regulatory import ActivityLog
from app.schemas import (
    BillUploadResponse,
    ComplaintDraftSchema,
    ComplaintUpdateRequest,
    InvestigationResponse,
    InvestigationStartRequest,
)
from app.services.pdf_report import generate_evidence_report_pdf
from app.services.storage import get_storage_backend

router = APIRouter(tags=["Investigations"])


@router.post("/bills/upload", response_model=BillUploadResponse)
async def upload_bill(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    raw_bytes = await file.read()
    valid, reason = validate_upload_file(
        filename=file.filename or "",
        content_type=file.content_type,
        size_bytes=len(raw_bytes),
        max_bytes=settings.max_upload_bytes,
    )
    if not valid:
        raise HTTPException(status_code=400, detail=reason)

    storage = get_storage_backend()
    storage_key = storage.save_bytes("bills", file.filename or "bill.pdf", raw_bytes)
    local_path = storage.get_local_path(storage_key)

    fields, raw_text, method, confidence = extract_bill_document(
        local_path, file.content_type or "application/pdf"
    )
    sha256_hash = compute_sha256(raw_bytes)

    upload = BillUpload(
        original_filename=file.filename or "bill.pdf",
        content_type=file.content_type or "application/octet-stream",
        file_size_bytes=len(raw_bytes),
        sha256_hash=sha256_hash,
        storage_key=storage_key,
        extraction_method=method,
        extraction_confidence=confidence,
        extracted_fields=fields,
        raw_extracted_text=raw_text[:10000],
    )
    db.add(upload)
    db.add(
        ActivityLog(
            actor="consumer_upload",
            action="uploaded_bill_document",
            entity_type="bill_upload",
            entity_id=upload.id,
            details={"method": method, "confidence": confidence},
        )
    )
    db.commit()
    db.refresh(upload)

    return BillUploadResponse(
        bill_upload_id=upload.id,
        original_filename=upload.original_filename,
        file_size_bytes=upload.file_size_bytes,
        sha256_hash=upload.sha256_hash,
        extraction_method=upload.extraction_method,
        extraction_confidence=upload.extraction_confidence,
        extracted_fields=upload.extracted_fields or {},
        raw_text_preview=(upload.raw_extracted_text or "")[:1200],
    )


@router.post("/investigations", response_model=InvestigationResponse)
def start_investigation(
    payload: InvestigationStartRequest,
    db: Session = Depends(get_db),
):
    merged_fields: dict = {}
    bill_upload_id: str | None = None

    if payload.demo_bill_id:
        demo = DEMO_BILL_SCENARIOS.get(payload.demo_bill_id)
        if not demo:
            raise HTTPException(status_code=404, detail="Unknown demo_bill_id.")
        merged_fields.update(demo["fields"])
        if not payload.complaint_text:
            payload.complaint_text = demo["default_complaint"]

    if payload.bill_upload_id:
        upload = db.query(BillUpload).filter(BillUpload.id == payload.bill_upload_id).first()
        if not upload:
            raise HTTPException(status_code=404, detail="Bill upload not found.")
        bill_upload_id = upload.id
        if upload.extracted_fields:
            merged_fields.update(upload.extracted_fields)

    if payload.override_fields:
        override_dict = payload.override_fields.model_dump(exclude_none=True)
        merged_fields.update(override_dict)

    if not merged_fields and not payload.demo_bill_id:
        raise HTTPException(
            status_code=400,
            detail="Provide a bill_upload_id, override_fields, or demo_bill_id to investigate.",
        )

    result = run_bill_investigation(
        db=db,
        raw_bill_fields=merged_fields,
        complaint_text=payload.complaint_text,
    )

    norm = result["normalized"]
    rule = result["rule"]
    breakdown = result["breakdown"]
    comp = result["comparison"]

    investigation = Investigation(
        bill_upload_id=bill_upload_id,
        tariff_rule_id=rule.id if rule else None,
        consumer_complaint_text=payload.complaint_text,
        input_channel=payload.input_channel,
        disco=norm.disco,
        consumer_category=norm.consumer_category,
        billing_period_start=norm.billing_period_start,
        billing_period_end=norm.billing_period_end,
        billing_month_label=norm.billing_month_label,
        masked_reference_no=mask_reference_number(merged_fields.get("reference_number")),
        status="completed",
        result_category=comp["result_category"],
        confidence_level=comp["confidence_level"],
        billed_total_pkr=comp["billed_total_pkr"],
        expected_total_pkr=comp["expected_total_pkr"],
        difference_pkr=comp["difference_pkr"],
        is_demo_calculation=rule.is_demo_data if rule else True,
        agent_mode=result["agent_mode"],
        summary_headline=result["headline"],
        plain_explanation=result["plain_explanation"],
        limitations=comp["limitations"],
        discrepancy_items=comp["discrepancy_items"],
        agent_trace=result["agent_trace"],
        supporting_sources=result["supporting_sources"],
    )
    db.add(investigation)
    db.flush()

    trace = CalculationTrace(
        investigation_id=investigation.id,
        tariff_rule_id=rule.id if rule else None,
        tariff_rule_code=rule.rule_code if rule else None,
        tariff_rule_version=rule.version if rule else None,
        normalized_inputs=norm.to_dict(),
        calculation_breakdown=breakdown or {},
        billed_vs_expected=comp,
    )
    db.add(trace)

    c_data = result["complaint"]
    draft = ComplaintDraft(
        investigation_id=investigation.id,
        subject=c_data["subject"],
        recipient_office=c_data["recipient_office"],
        body_text=c_data["body_text"],
        consumer_approved=False,
        official_channels=result["official_channels"],
    )
    db.add(draft)
    db.add(
        ActivityLog(
            actor="bill_investigation_agent",
            action="completed_investigation",
            entity_type="investigation",
            entity_id=investigation.id,
            details={
                "result_category": comp["result_category"],
                "agent_mode": result["agent_mode"],
                "disco": norm.disco,
            },
        )
    )
    db.commit()

    return _load_investigation_or_404(db, investigation.id)


def _load_investigation_or_404(db: Session, investigation_id: str) -> Investigation:
    inv = (
        db.query(Investigation)
        .options(
            joinedload(Investigation.calculation_trace),
            joinedload(Investigation.complaint_draft),
        )
        .filter(Investigation.id == investigation_id)
        .first()
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    return inv


@router.get("/investigations", response_model=List[InvestigationResponse])
def list_investigations(limit: int = 30, db: Session = Depends(get_db)):
    items = (
        db.query(Investigation)
        .options(
            joinedload(Investigation.calculation_trace),
            joinedload(Investigation.complaint_draft),
        )
        .order_by(Investigation.created_at.desc())
        .limit(min(limit, 100))
        .all()
    )
    return items


@router.get("/investigations/{investigation_id}", response_model=InvestigationResponse)
def get_investigation(investigation_id: str, db: Session = Depends(get_db)):
    return _load_investigation_or_404(db, investigation_id)


@router.patch("/investigations/{investigation_id}/complaint", response_model=ComplaintDraftSchema)
def update_complaint_draft(
    investigation_id: str,
    payload: ComplaintUpdateRequest,
    db: Session = Depends(get_db),
):
    inv = _load_investigation_or_404(db, investigation_id)
    draft = inv.complaint_draft
    if not draft:
        raise HTTPException(status_code=404, detail="Complaint draft not found.")

    if payload.subject is not None:
        draft.subject = payload.subject
    if payload.recipient_office is not None:
        draft.recipient_office = payload.recipient_office
    if payload.body_text is not None:
        draft.body_text = payload.body_text
    if payload.consumer_approved is not None:
        draft.consumer_approved = payload.consumer_approved
        draft.approved_at = datetime.now(timezone.utc) if payload.consumer_approved else None

    db.commit()
    db.refresh(draft)
    return draft


@router.get("/investigations/{investigation_id}/report.pdf")
def download_investigation_pdf(investigation_id: str, db: Session = Depends(get_db)):
    inv = _load_investigation_or_404(db, investigation_id)
    pdf_bytes = generate_evidence_report_pdf(inv)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="bill-wakeel-report-{inv.id[:8]}.pdf"'
        },
    )
