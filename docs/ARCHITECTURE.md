# Bill Wakeel — System Architecture

## 1. High-Level Overview

Bill Wakeel separates **probabilistic language/vision understanding** (Gemini AI Agents) from **deterministic financial verification** (Python Calculation Engine) and **human-verified regulatory governance** (Admin Review Queue).

```
+-------------------------------------------------------------------+
|                     Next.js Frontend (App Router)                 |
|  Public Landing | Consumer Portal | Regulatory Intel | Admin UI   |
+---------------------------------+---------------------------------+
                                  | REST JSON + Multipart Upload
                                  v
+-------------------------------------------------------------------+
|                      FastAPI Backend (/api/v1)                    |
|                                                                   |
|  +-----------------------------+  +----------------------------+  |
|  |  Bill Investigation Agent   |  | Regulatory Intelligence    |  |
|  |  (Gemini Tools / Fallback)  |  | Agent (Monitor + Extract)  |  |
|  +--------------+--------------+  +-------------+--------------+  |
|                 |                               |                 |
|                 v                               v                 |
|  +-----------------------------+  +----------------------------+  |
|  | Deterministic Calculation   |  | Regulatory Knowledge Base  |  |
|  | Engine (Pure Python)        |  | (Versioned Rules + Review) |  |
|  | - Normalizer                |  +-------------+--------------+  |
|  | - Rule Selector             |                |                 |
|  | - Slab & ToU Calculator     |                |                 |
|  | - Adjustments & Taxes       |                |                 |
|  | - Discrepancy Comparator    |                |                 |
|  +--------------+--------------+                |                 |
|                 |                               |                 |
|                 +---------------+---------------+                 |
|                                 v                                 |
|  +-----------------------------+  +----------------------------+  |
|  | SQLAlchemy + Alembic        |  | Storage Abstraction        |  |
|  | (PostgreSQL / SQLite dev)   |  | (Local Private / S3 ready) |  |
|  +-----------------------------+  +----------------------------+  |
+-------------------------------------------------------------------+
```

## 2. Key Architectural Decisions

### 2.1 Zero LLM Arithmetic
LLMs are prone to rounding errors, hallucinated tariff slabs, and non-deterministic math. In Bill Wakeel, Gemini is strictly restricted to:
1. Interpreting unstructured consumer complaints (English / Roman Urdu).
2. Assisting with OCR/document field extraction when a scanned image is uploaded.
3. Calling structured backend tools (`run_deterministic_calculation`, `lookup_verified_tariff_rules`) and translating the exact returned breakdown into plain, empathetic consumer explanations.

### 2.2 Time-Bound Regulatory Versioning
Electricity tariffs change through SROs, Fuel Price Adjustments (FPA), and Quarterly Tariff Adjustments (QTA). A bill for August cannot blindly be evaluated with December rules.
- Every `TariffRule` has `effective_from`, `effective_to`, `status` (`proposed`, `approved`, `notified`, `effective`, `superseded`, `rejected`), and `verification_status` (`verified`, `pending_review`, `conflicted`, `rejected`).
- Only `verified` rules matching the bill's `billing_period_start` / `billing_period_end` are eligible for investigation calculations.

### 2.3 Human-in-the-Loop Regulatory Safety
The Regulatory Intelligence Agent never auto-activates uncertain or conflicting extractions. Newly discovered documents produce candidate rules with `verification_status = "pending_review"`, which must be approved in the Admin Review Interface before affecting consumer investigations.

### 2.4 Six Official Investigation Outcomes
Every investigation terminates in one of six honest, well-defined classifications:
1. `confirmed_calculation_discrepancy` — Verified arithmetic or slab application mismatch against active rules.
2. `potential_tariff_or_regulatory_issue` — Applied tariff rate, FPA, or QTA differs from verified regulatory schedule.
3. `unusual_charge_requiring_verification` — Surcharge, arrear, or line item outside standard verified parameters.
4. `consistent_with_verified_rules` — Billed charges align within rounding tolerance with verified rules.
5. `insufficient_information` — Missing required bill fields or no verified tariff rules covering the bill's DISCO/category/period.
6. `possible_meter_or_reading_issue` — Consumption spike or reading anomaly that cannot be resolved from paper alone and requires physical meter/reading verification.

### 2.5 Database & Deployment Flexibility
- **Production:** PostgreSQL via `DATABASE_URL=postgresql://...` with Alembic migrations.
- **Local Windows 11 Demo:** Portable SQLAlchemy column types allow automatic fallback to local SQLite (`./data/bill_wakeel.db`) if PostgreSQL is not installed locally.
- **Storage:** `StorageBackend` abstract interface with `LocalStorageBackend` (private folder outside web root) and clean extension point for S3 / GCS / Cloudflare R2.
