"""Pydantic schemas for requests, responses, calculation engine, and regulatory APIs."""

from datetime import date, datetime
from typing import Any, List, Optional
from pydantic import BaseModel, Field


class SystemStatusResponse(BaseModel):
    app_name: str
    version: str
    environment: str
    gemini_configured: bool
    agent_mode: str
    database_dialect: str
    storage_backend: str
    ocr_tesseract_available: bool
    regulatory_scheduler_enabled: bool
    configuration_notices: List[str] = Field(default_factory=list)


class TariffSlabSchema(BaseModel):
    id: Optional[str] = None
    slab_label: str
    min_units: int
    max_units: Optional[int] = None
    rate_per_unit_pkr: float


class TariffRuleSchema(BaseModel):
    id: str
    source_document_id: Optional[str] = None
    rule_code: str
    version: int
    title: str
    disco: str
    utility_type: str
    consumer_category: str
    lifecycle_status: str
    verification_status: str
    is_demo_data: bool
    effective_from: date
    effective_to: Optional[date] = None
    fixed_charge_pkr: float
    fixed_charge_threshold_units: Optional[int] = None
    fpa_rate_per_unit: float
    qtr_rate_per_unit: float
    electricity_duty_pct: float
    gst_pct: float
    tv_fee_pkr: float
    peak_rate_per_unit: Optional[float] = None
    offpeak_rate_per_unit: Optional[float] = None
    slab_mode: str
    conflict_notes: Optional[str] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    slabs: List[TariffSlabSchema] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class RegulatorySourceCreate(BaseModel):
    name: str
    authority: str
    disco_scope: str = "IESCO"
    utility_type: str = "electricity"
    source_url: str
    source_format: str = "html_pdf"
    monitoring_enabled: bool = True
    notes: Optional[str] = None


class RegulatorySourceSchema(BaseModel):
    id: str
    name: str
    authority: str
    disco_scope: str
    utility_type: str
    source_url: str
    source_format: str
    monitoring_enabled: bool
    status: str
    notes: Optional[str] = None
    last_checked_at: Optional[datetime] = None
    last_check_result: Optional[str] = None

    model_config = {"from_attributes": True}


class RegulatoryDocumentSchema(BaseModel):
    id: str
    source_id: str
    title: str
    document_type: str
    document_url: str
    sha256_hash: str
    publication_date: Optional[date] = None
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None
    processing_status: str
    is_demo_data: bool
    extracted_summary: Optional[str] = None
    collected_at: datetime

    model_config = {"from_attributes": True}


class AdminRuleReviewRequest(BaseModel):
    decision: str = Field(..., pattern="^(approve|reject|mark_conflicted)$")
    reviewer_name: str = Field(default="Admin Reviewer")
    notes: Optional[str] = None


class NormalizedBillInput(BaseModel):
    disco: str = "IESCO"
    consumer_category: str = "domestic_unprotected"
    billing_period_start: Optional[date] = None
    billing_period_end: Optional[date] = None
    billing_month_label: Optional[str] = None
    reference_number: Optional[str] = None
    units_consumed: Optional[int] = None
    peak_units: Optional[int] = None
    offpeak_units: Optional[int] = None
    exported_solar_units: Optional[int] = None
    previous_reading: Optional[int] = None
    current_reading: Optional[int] = None
    previous_6_month_avg_units: Optional[int] = None
    billed_energy_charges_pkr: Optional[float] = None
    billed_fixed_charges_pkr: Optional[float] = None
    billed_fpa_pkr: Optional[float] = None
    billed_qtr_pkr: Optional[float] = None
    billed_electricity_duty_pkr: Optional[float] = None
    billed_gst_pkr: Optional[float] = None
    billed_tv_fee_pkr: Optional[float] = None
    billed_other_charges_pkr: Optional[float] = None
    billed_arrears_pkr: Optional[float] = None
    billed_total_pkr: Optional[float] = None
    late_payment_surcharge_pkr: Optional[float] = None
    meter_status_note: Optional[str] = None


class BillUploadResponse(BaseModel):
    bill_upload_id: str
    original_filename: str
    file_size_bytes: int
    sha256_hash: str
    extraction_method: str
    extraction_confidence: float
    extracted_fields: dict[str, Any]
    raw_text_preview: str


class InvestigationStartRequest(BaseModel):
    bill_upload_id: Optional[str] = None
    complaint_text: Optional[str] = None
    input_channel: str = "text"
    override_fields: Optional[NormalizedBillInput] = None
    demo_bill_id: Optional[str] = None


class ComplaintDraftSchema(BaseModel):
    id: str
    investigation_id: str
    subject: str
    recipient_office: str
    body_text: str
    consumer_approved: bool
    approved_at: Optional[datetime] = None
    official_channels: List[dict[str, Any]] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class ComplaintUpdateRequest(BaseModel):
    subject: Optional[str] = None
    recipient_office: Optional[str] = None
    body_text: Optional[str] = None
    consumer_approved: Optional[bool] = None


class CalculationTraceSchema(BaseModel):
    tariff_rule_id: Optional[str] = None
    tariff_rule_code: Optional[str] = None
    tariff_rule_version: Optional[int] = None
    normalized_inputs: dict[str, Any]
    calculation_breakdown: dict[str, Any]
    billed_vs_expected: dict[str, Any]

    model_config = {"from_attributes": True}


class InvestigationResponse(BaseModel):
    id: str
    bill_upload_id: Optional[str] = None
    tariff_rule_id: Optional[str] = None
    consumer_complaint_text: Optional[str] = None
    input_channel: str
    disco: str
    consumer_category: str
    billing_period_start: Optional[date] = None
    billing_period_end: Optional[date] = None
    billing_month_label: Optional[str] = None
    masked_reference_no: Optional[str] = None
    status: str
    result_category: str
    confidence_level: str
    billed_total_pkr: Optional[float] = None
    expected_total_pkr: Optional[float] = None
    difference_pkr: Optional[float] = None
    is_demo_calculation: bool
    agent_mode: str
    summary_headline: str
    plain_explanation: str
    limitations: List[str] = Field(default_factory=list)
    discrepancy_items: List[dict[str, Any]] = Field(default_factory=list)
    agent_trace: List[dict[str, Any]] = Field(default_factory=list)
    supporting_sources: List[dict[str, Any]] = Field(default_factory=list)
    calculation_trace: Optional[CalculationTraceSchema] = None
    complaint_draft: Optional[ComplaintDraftSchema] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ActivityLogSchema(BaseModel):
    id: str
    actor: str
    action: str
    entity_type: str
    entity_id: Optional[str] = None
    details: Optional[dict[str, Any]] = None
    created_at: datetime

    model_config = {"from_attributes": True}
