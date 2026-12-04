"""System status, health, and demo bill endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import engine, get_db
from app.document_processing.demo_bills import generate_demo_bill_pdf, list_demo_bills
from app.document_processing.extractor import is_tesseract_available
from app.models.investigation import Investigation
from app.models.regulatory import RegulatoryDocument, RegulatorySource, TariffRule
from app.schemas import SystemStatusResponse

router = APIRouter(tags=["System"])


@router.get("/health")
def health_check():
    return {"status": "ok", "service": "bill-wakeel-backend"}


@router.get("/system/status", response_model=SystemStatusResponse)
def get_system_status():
    settings = get_settings()
    notices = []
    if not settings.gemini_configured:
        notices.append(
            "GEMINI_API_KEY is not configured. AI agents are running in structured Demo Fallback Mode; deterministic bill calculations remain 100% active."
        )
    if engine.dialect.name == "sqlite":
        notices.append(
            "Running with zero-setup local SQLite database for Windows 11 development. Set DATABASE_URL to PostgreSQL for production."
        )
    if not is_tesseract_available():
        notices.append(
            "Local Tesseract OCR binary not found. Digital PDFs use PyMuPDF; scanned images use Gemini Vision (when key is added) or editable field confirmation."
        )
    return SystemStatusResponse(
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        gemini_configured=settings.gemini_configured,
        agent_mode="gemini_tools" if settings.gemini_configured else "demo_fallback",
        database_dialect=engine.dialect.name,
        storage_backend=settings.STORAGE_BACKEND,
        ocr_tesseract_available=is_tesseract_available(),
        regulatory_scheduler_enabled=settings.ENABLE_REGULATORY_SCHEDULER,
        configuration_notices=notices,
    )


@router.get("/system/metrics")
def get_overview_metrics(db: Session = Depends(get_db)):
    return {
        "total_investigations": db.query(Investigation).count(),
        "monitored_sources": db.query(RegulatorySource).filter(RegulatorySource.monitoring_enabled.is_(True)).count(),
        "collected_documents": db.query(RegulatoryDocument).count(),
        "verified_rules": db.query(TariffRule).filter(TariffRule.verification_status == "verified").count(),
        "pending_review_rules": db.query(TariffRule).filter(TariffRule.verification_status == "pending_review").count(),
        "conflicted_rules": db.query(TariffRule).filter(TariffRule.verification_status == "conflicted").count(),
    }


@router.get("/demo/bills")
def get_demo_bills():
    return {"demo_bills": list_demo_bills()}


@router.get("/demo/bills/{scenario_id}/pdf")
def download_demo_bill_pdf(scenario_id: str):
    try:
        pdf_bytes = generate_demo_bill_pdf(scenario_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Demo bill scenario not found.")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{scenario_id}.pdf"'},
    )
