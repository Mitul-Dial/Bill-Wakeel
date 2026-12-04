"""Regulatory intelligence ORM models: sources, documents, tariff rules, slabs, and activity logs."""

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


class RegulatorySource(Base):
    """Official regulatory or DISCO source monitored by the Regulatory Intelligence Agent."""

    __tablename__ = "regulatory_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    authority: Mapped[str] = mapped_column(String(100), nullable=False)  # NEPRA, IESCO, Power Division
    disco_scope: Mapped[str] = mapped_column(String(100), default="IESCO")
    utility_type: Mapped[str] = mapped_column(String(50), default="electricity")
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    source_format: Mapped[str] = mapped_column(String(50), default="html_pdf")
    monitoring_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[str] = mapped_column(String(50), default="active")  # active, paused, unreachable, planned
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_check_result: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    documents: Mapped[List["RegulatoryDocument"]] = relationship(
        "RegulatoryDocument", back_populates="source", cascade="all, delete-orphan"
    )


class RegulatoryDocument(Base):
    """Collected regulatory document (PDF, HTML notice, or demo reference pack) with hash provenance."""

    __tablename__ = "regulatory_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    source_id: Mapped[str] = mapped_column(ForeignKey("regulatory_sources.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    document_type: Mapped[str] = mapped_column(String(100), default="tariff_notification")
    document_url: Mapped[str] = mapped_column(String(500), nullable=False)
    storage_key: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    publication_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    effective_from: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    effective_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    processing_status: Mapped[str] = mapped_column(
        String(50), default="processed"
    )  # pending, extracted, processed, failed, conflict_detected
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False)
    extracted_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    source: Mapped["RegulatorySource"] = relationship("RegulatorySource", back_populates="documents")
    tariff_rules: Mapped[List["TariffRule"]] = relationship(
        "TariffRule", back_populates="source_document"
    )


class TariffRule(Base):
    """Versioned, time-bound tariff rule set used by the deterministic calculation engine."""

    __tablename__ = "tariff_rules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    source_document_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("regulatory_documents.id"), nullable=True
    )
    rule_code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    version: Mapped[int] = mapped_column(default=1)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    disco: Mapped[str] = mapped_column(String(50), default="IESCO", index=True)
    utility_type: Mapped[str] = mapped_column(String(50), default="electricity")
    consumer_category: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )  # domestic_unprotected, domestic_protected, domestic_tou, commercial, etc.
    lifecycle_status: Mapped[str] = mapped_column(
        String(50), default="effective"
    )  # proposed, approved, notified, effective, superseded
    verification_status: Mapped[str] = mapped_column(
        String(50), default="pending_review"
    )  # verified, pending_review, conflicted, rejected
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=True)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    # Structured parameters used by deterministic calculation engine
    fixed_charge_pkr: Mapped[float] = mapped_column(Float, default=0.0)
    fixed_charge_threshold_units: Mapped[Optional[int]] = mapped_column(nullable=True)
    fpa_rate_per_unit: Mapped[float] = mapped_column(Float, default=0.0)
    qtr_rate_per_unit: Mapped[float] = mapped_column(Float, default=0.0)
    electricity_duty_pct: Mapped[float] = mapped_column(Float, default=1.5)
    gst_pct: Mapped[float] = mapped_column(Float, default=18.0)
    tv_fee_pkr: Mapped[float] = mapped_column(Float, default=35.0)
    peak_rate_per_unit: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    offpeak_rate_per_unit: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    slab_mode: Mapped[str] = mapped_column(
        String(50), default="progressive"
    )  # progressive, flat_highest_slab, tou
    additional_parameters: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)

    conflict_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    source_document: Mapped[Optional["RegulatoryDocument"]] = relationship(
        "RegulatoryDocument", back_populates="tariff_rules"
    )
    slabs: Mapped[List["TariffSlab"]] = relationship(
        "TariffSlab",
        back_populates="tariff_rule",
        cascade="all, delete-orphan",
        order_by="TariffSlab.min_units",
    )


class TariffSlab(Base):
    """Consumption unit slab belonging to a specific TariffRule version."""

    __tablename__ = "tariff_slabs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    tariff_rule_id: Mapped[str] = mapped_column(ForeignKey("tariff_rules.id"), nullable=False)
    slab_label: Mapped[str] = mapped_column(String(100), nullable=False)
    min_units: Mapped[int] = mapped_column(nullable=False)
    max_units: Mapped[Optional[int]] = mapped_column(nullable=True)  # None = open-ended
    rate_per_unit_pkr: Mapped[float] = mapped_column(Float, nullable=False)

    tariff_rule: Mapped["TariffRule"] = relationship("TariffRule", back_populates="slabs")


class ActivityLog(Base):
    """Audit trail for regulatory scans, admin approvals, and investigation pipeline events."""

    __tablename__ = "activity_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    actor: Mapped[str] = mapped_column(String(100), nullable=False)
    action: Mapped[str] = mapped_column(String(150), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    details: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
