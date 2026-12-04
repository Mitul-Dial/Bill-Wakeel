"""Consumer bill uploads, investigation results, calculation traces, and complaint drafts."""

from datetime import date, datetime
from typing import Any, List, Optional
import uuid

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    JSON,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class BillUpload(Base):
    """Uploaded consumer electricity bill stored privately via StorageBackend."""

    __tablename__ = "bill_uploads"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    extraction_method: Mapped[str] = mapped_column(String(80), default="pending")
    extraction_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    extracted_fields: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    raw_extracted_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    investigations: Mapped[List["Investigation"]] = relationship(
        "Investigation", back_populates="bill_upload", cascade="all, delete-orphan"
    )


class Investigation(Base):
    """Full investigation record combining extracted bill fields, rules, deterministic math, and explanation."""

    __tablename__ = "investigations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    bill_upload_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("bill_uploads.id"), nullable=True
    )
    tariff_rule_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("tariff_rules.id"), nullable=True
    )

    # Consumer query & metadata
    consumer_complaint_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    input_channel: Mapped[str] = mapped_column(String(40), default="text")  # text, voice, upload_only
    disco: Mapped[str] = mapped_column(String(50), default="IESCO")
    consumer_category: Mapped[str] = mapped_column(String(100), default="domestic_unprotected")
    billing_period_start: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    billing_period_end: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    billing_month_label: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    masked_reference_no: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)

    # Investigation classification & metrics
    status: Mapped[str] = mapped_column(String(40), default="completed")
    result_category: Mapped[str] = mapped_column(
        String(80), nullable=False
    )  # 1 of 6 official categories
    confidence_level: Mapped[str] = mapped_column(String(40), default="medium")  # high, medium, low
    billed_total_pkr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    expected_total_pkr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    difference_pkr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_demo_calculation: Mapped[bool] = mapped_column(Boolean, default=True)
    agent_mode: Mapped[str] = mapped_column(String(50), default="demo_fallback")  # gemini_tools | demo_fallback

    # Structured evidence & consumer-friendly narrative
    summary_headline: Mapped[str] = mapped_column(String(300), nullable=False)
    plain_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    limitations: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    discrepancy_items: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    agent_trace: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    supporting_sources: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    bill_upload: Mapped[Optional["BillUpload"]] = relationship(
        "BillUpload", back_populates="investigations"
    )
    calculation_trace: Mapped[Optional["CalculationTrace"]] = relationship(
        "CalculationTrace",
        back_populates="investigation",
        uselist=False,
        cascade="all, delete-orphan",
    )
    complaint_draft: Mapped[Optional["ComplaintDraft"]] = relationship(
        "ComplaintDraft",
        back_populates="investigation",
        uselist=False,
        cascade="all, delete-orphan",
    )


class CalculationTrace(Base):
    """Immutable audit record of deterministic calculation inputs, rule version, breakdown, and outputs."""

    __tablename__ = "calculation_traces"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    investigation_id: Mapped[str] = mapped_column(
        ForeignKey("investigations.id"), nullable=False, unique=True
    )
    tariff_rule_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    tariff_rule_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    tariff_rule_version: Mapped[Optional[int]] = mapped_column(nullable=True)
    normalized_inputs: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    calculation_breakdown: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    billed_vs_expected: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    investigation: Mapped["Investigation"] = relationship(
        "Investigation", back_populates="calculation_trace"
    )


class ComplaintDraft(Base):
    """Consumer-reviewable complaint letter and official escalation channel guide."""

    __tablename__ = "complaint_drafts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    investigation_id: Mapped[str] = mapped_column(
        ForeignKey("investigations.id"), nullable=False, unique=True
    )
    subject: Mapped[str] = mapped_column(String(300), nullable=False)
    recipient_office: Mapped[str] = mapped_column(String(200), nullable=False)
    body_text: Mapped[str] = mapped_column(Text, nullable=False)
    consumer_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    official_channels: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    pdf_report_storage_key: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    investigation: Mapped["Investigation"] = relationship(
        "Investigation", back_populates="complaint_draft"
    )
