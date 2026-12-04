export type ResultCategory =
  | "confirmed_calculation_discrepancy"
  | "potential_tariff_or_regulatory_issue"
  | "unusual_charge_requiring_verification"
  | "consistent_with_verified_rules"
  | "insufficient_information"
  | "possible_meter_or_reading_issue";

export interface SystemStatus {
  app_name: string;
  version: string;
  environment: string;
  gemini_configured: boolean;
  agent_mode: string;
  database_dialect: string;
  storage_backend: string;
  ocr_tesseract_available: boolean;
  regulatory_scheduler_enabled: boolean;
  configuration_notices: string[];
}

export interface OverviewMetrics {
  total_investigations: number;
  monitored_sources: number;
  collected_documents: number;
  verified_rules: number;
  pending_review_rules: number;
  conflicted_rules: number;
}

export interface DemoBillScenario {
  id: string;
  title: string;
  description: string;
  default_complaint: string;
  fields: Record<string, any>;
}

export interface BillUploadResult {
  bill_upload_id: string;
  original_filename: string;
  file_size_bytes: number;
  sha256_hash: string;
  extraction_method: string;
  extraction_confidence: number;
  extracted_fields: Record<string, any>;
  raw_text_preview: string;
}

export interface ComplaintDraft {
  id: string;
  investigation_id: string;
  subject: string;
  recipient_office: string;
  body_text: string;
  consumer_approved: boolean;
  approved_at: string | null;
  official_channels: Array<{
    channel_name: string;
    level: string;
    target: string;
    url: string;
    notes: string;
  }>;
}

export interface CalculationTrace {
  tariff_rule_id: string | null;
  tariff_rule_code: string | null;
  tariff_rule_version: number | null;
  normalized_inputs: Record<string, any>;
  calculation_breakdown: {
    slab_breakdown?: Array<{
      slab_label: string;
      units_in_slab: number;
      rate_per_unit_pkr: number;
      amount_pkr: number;
    }>;
    energy_charges_pkr?: number;
    fixed_charges_pkr?: number;
    fpa_pkr?: number;
    qtr_pkr?: number;
    electricity_duty_pkr?: number;
    gst_pkr?: number;
    tv_fee_pkr?: number;
    total_taxes_pkr?: number;
    expected_total_pkr?: number;
    notes?: string[];
    is_demo_data?: boolean;
  };
  billed_vs_expected: {
    result_category: ResultCategory;
    result_label: string;
    confidence_level: string;
    line_comparison?: Array<{
      component: string;
      billed_pkr: number | null;
      expected_pkr: number | null;
      difference_pkr: number | null;
      status: string;
    }>;
  };
}

export interface Investigation {
  id: string;
  bill_upload_id: string | null;
  tariff_rule_id: string | null;
  consumer_complaint_text: string | null;
  input_channel: string;
  disco: string;
  consumer_category: string;
  billing_period_start: string | null;
  billing_period_end: string | null;
  billing_month_label: string | null;
  masked_reference_no: string | null;
  status: string;
  result_category: ResultCategory;
  confidence_level: string;
  billed_total_pkr: number | null;
  expected_total_pkr: number | null;
  difference_pkr: number | null;
  is_demo_calculation: boolean;
  agent_mode: string;
  summary_headline: string;
  plain_explanation: string;
  limitations: string[];
  discrepancy_items: Array<Record<string, any>>;
  agent_trace: Array<{ step: string; tool?: string; mode?: string; status?: string; detail?: string; summary?: string }>;
  supporting_sources: Array<Record<string, any>>;
  calculation_trace: CalculationTrace | null;
  complaint_draft: ComplaintDraft | null;
  created_at: string;
}

export interface RegulatorySource {
  id: string;
  name: string;
  authority: string;
  disco_scope: string;
  utility_type: string;
  source_url: string;
  source_format: string;
  monitoring_enabled: boolean;
  status: string;
  notes: string | null;
  last_checked_at: string | null;
  last_check_result: string | null;
}

export interface RegulatoryDocument {
  id: string;
  source_id: string;
  title: string;
  document_type: string;
  document_url: string;
  sha256_hash: string;
  publication_date: string | null;
  effective_from: string | null;
  effective_to: string | null;
  processing_status: string;
  is_demo_data: boolean;
  extracted_summary: string | null;
  collected_at: string;
}

export interface TariffSlab {
  id?: string;
  slab_label: string;
  min_units: number;
  max_units: number | null;
  rate_per_unit_pkr: number;
}

export interface TariffRule {
  id: string;
  source_document_id: string | null;
  rule_code: string;
  version: number;
  title: string;
  disco: string;
  utility_type: string;
  consumer_category: string;
  lifecycle_status: string;
  verification_status: string;
  is_demo_data: boolean;
  effective_from: string;
  effective_to: string | null;
  fixed_charge_pkr: number;
  fixed_charge_threshold_units: number | null;
  fpa_rate_per_unit: number;
  qtr_rate_per_unit: number;
  electricity_duty_pct: number;
  gst_pct: number;
  tv_fee_pkr: number;
  peak_rate_per_unit: number | null;
  offpeak_rate_per_unit: number | null;
  slab_mode: string;
  conflict_notes: string | null;
  reviewed_by: string | null;
  reviewed_at: string | null;
  slabs: TariffSlab[];
}

export interface ActivityLog {
  id: string;
  actor: string;
  action: string;
  entity_type: string;
  entity_id: string | null;
  details: Record<string, any> | null;
  created_at: string;
}
