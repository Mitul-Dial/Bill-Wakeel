# Bill Wakeel — Implementation Plan

**Event:** DevFest Pakistan 2026 Buildathon — Theme: *"Agents of Change"*  
**Purpose:** AI-powered electricity bill investigation, deterministic tariff verification, regulatory intelligence, and consumer complaint preparation platform for Pakistani electricity consumers.

---

## 1. Guiding Principles & Guardrails

1. **Deterministic Math Only:** LLMs (Gemini) never perform financial arithmetic. All slab calculations, fixed charges, FPA/QTA adjustments, taxes, and discrepancy checks run inside a pure Python deterministic calculation engine.
2. **Traceable Provenance:** Every verified tariff rule is linked to a regulatory source document URL, SHA-256 hash, publication date, effective date window, and version number.
3. **Honest Demo Boundaries:** Development uses explicitly labelled `DEMO / ILLUSTRATIVE` tariff schedules alongside real public IESCO/NEPRA source monitoring metadata. Uncertain or conflicting regulatory extractions are flagged `pending_review` and never auto-activated.
4. **Consumer Privacy & Security:** Uploaded bills are stored in private local/abstracted storage (`storage/`), validated by extension/MIME/size, and never served as public static files.
5. **Graceful Degradation:** Missing `GEMINI_API_KEY` or missing PostgreSQL/Tesseract never crashes the app. Gemini falls back to structured Demo Agent Mode; SQLAlchemy works with PostgreSQL (`DATABASE_URL`) or zero-setup local SQLite.

---

## 2. Phase Breakdown

### Phase 1 — Foundation
- Monorepo layout (`frontend/`, `backend/`, `docs/`).
- `.env.example`, `.gitignore`, `README.md`, architecture & API documentation.

### Phase 2 — Backend, Database & Storage
- FastAPI application with versioned `/api/v1` router, CORS, structured error handling, and health/config status endpoints.
- SQLAlchemy 2.0 ORM + Alembic migrations supporting PostgreSQL and local SQLite fallback:
  - `regulatory_sources`, `regulatory_documents`, `tariff_rules`, `tariff_slabs`
  - `bill_uploads`, `investigations`, `calculation_traces`, `complaint_drafts`, `activity_logs`
- `StorageService` abstraction (`LocalStorageBackend` implemented, S3-compatible interface stubbed for cloud deployment).
- File validation (PDF/PNG/JPG/WEBP, max 10 MB, SHA-256 hashing).

### Phase 3 — Deterministic Calculation Engine
- Pure Python modules under `backend/app/calculation_engine/`:
  - `normalizer.py`: validates and normalizes extracted bill fields & detects missing inputs (`insufficient_information`).
  - `rule_selector.py`: selects verified, active tariff rules matching DISCO, consumer category, and billing period effective dates.
  - `slab_calculator.py`: computes progressive/non-progressive protected & non-protected domestic slabs, Time-of-Use (Peak/Off-Peak), and slab-transition flags.
  - `adjustments.py`: Fuel Price Adjustment (FPA), Quarterly Tariff Adjustment (QTA), fixed charges, and seasonal rules.
  - `taxes.py`: Electricity Duty, GST, TV Fee, Income Tax/Further Tax thresholds.
  - `comparator.py`: compares billed vs. expected line items, classifies into the 6 official investigation outcomes, and builds traceable step-by-step explanations.
- Comprehensive `pytest` suite covering slab boundaries, protected vs. non-protected transitions, historical effective-date rule selection, missing data handling, and discrepancy classification.

### Phase 4 — Document Processing & Two AI Agents
- **Document Processing (`backend/app/document_processing/`):**
  - PyMuPDF (`fitz`) text & metadata extraction for digital PDFs.
  - Optional `pytesseract` OCR + Gemini Vision multimodal fallback when `GEMINI_API_KEY` is present.
  - Structured Pakistani electricity bill field parser + 3 bundled Demo Bill PDFs (consistent, slab overcharge, FPA/tax mismatch) for immediate live testing.
- **Regulatory Intelligence Agent (`backend/app/agents/regulatory_agent/`):**
  - Monitors configured official sources (starting with IESCO & NEPRA public tariff/notification pages).
  - Fetches HTML/PDFs safely, hashes documents, extracts structured candidate rules via Gemini tool calling (or deterministic parser fallback), detects conflicts/overlaps, and queues uncertain rules for admin review.
  - Background APScheduler job (configurable interval, safe in single-worker mode).
- **Bill Investigation Agent (`backend/app/agents/investigation_agent/`):**
  - Tool-calling orchestrator using `google-genai` (or deterministic structured pipeline in Demo Mode).
  - Tools: `extract_bill_fields`, `lookup_verified_tariff_rules`, `run_deterministic_calculation`, `classify_investigation`, `draft_consumer_complaint`.
  - Produces plain-language consumer explanations, confidence levels, limitations, and official channel guidance (IESCO 118 / CMS, NEPRA Consumer Affairs, Wafaqi Mohtasib).

### Phase 5 — Complaint Generation & PDF Evidence Reports
- Generates editable, consumer-approved formal complaint letters (English + plain summary) citing exact line-item differences, calculation math, and regulatory document provenance.
- Generates downloadable PDF Evidence Reports via ReportLab (`backend/app/services/pdf_report.py`) containing bill summary, tariff rule version, calculation breakdown table, discrepancy highlights, limitations, and verified official submission channels (clearly noting no auto-submission).

### Phase 6 — Frontend (Next.js + React + TypeScript + Tailwind CSS)
- Clean, trust-oriented civic/fintech aesthetic (warm slate, deep emerald/teal, crisp tabular numbers, zero generic AI clutter).
- **Public Landing Page (`/`)**: Hero, How It Works, Trust & Deterministic Verification, Supported Discrepancy Outcomes, Demo & Architecture transparency, CTA.
- **Consumer Workspace (`/investigate`, `/dashboard`, `/investigations/[id]`, `/history`, `/settings`)**:
  - Drag-and-drop PDF/image upload + one-click Load Demo Bill selector.
  - Text complaint input + Browser Web Speech API voice input (with graceful unsupported-browser fallback).
  - Transparent multi-step investigation timeline.
  - Detailed results: Verdict badge, side-by-side Billed vs. Expected table, slab breakdown chart, regulatory provenance cards, limitations/confidence box.
  - Editable Complaint Draft & PDF Evidence Report download.
- **Regulatory Intelligence Dashboard (`/regulatory`)**: Monitored sources, collected documents, document processing status, extracted tariff rules, effective date history, verification badges, conflict alerts.
- **Admin Review Interface (`/admin`)**: Separate administrative view to approve/reject pending rules, resolve conflicts, trigger source syncs, add monitored sources, and inspect system activity logs.

### Phase 7 — Verification, Docs & Deliverable Archive
- Run backend `pytest` suite, API integration checks, and Next.js production build.
- Start backend and frontend locally to verify end-to-end flows.
- Create and verify `bill-wakeel.zip` excluding build artifacts, virtualenvs, `node_modules`, and secrets.
