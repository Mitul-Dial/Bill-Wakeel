# Bill Wakeel — REST API Documentation

Base URL (local development): `http://localhost:8000/api/v1`  
Interactive Swagger UI: `http://localhost:8000/docs`

---

## System & Demo Endpoints

- `GET /health` — Service liveness check.
- `GET /system/status` — Returns Gemini configuration status, agent mode (`gemini_tools` vs. `demo_fallback`), database dialect, OCR availability, and user-facing configuration notices.
- `GET /system/metrics` — Summary counts of investigations, monitored sources, collected documents, and verified/pending/conflicted rules.
- `GET /demo/bills` — Lists 3 clearly labelled DEMO electricity bill scenarios for instant demonstration.
- `GET /demo/bills/{scenario_id}/pdf` — Downloads a sample DEMO PDF bill that can be re-uploaded to test PyMuPDF extraction end-to-end.

## Consumer Bill & Investigation Endpoints

- `POST /bills/upload` (`multipart/form-data`, `file`) — Validates file type (PDF, PNG, JPG, JPEG, WEBP) and size (<= 10 MB), stores privately via `StorageBackend`, and extracts fields via PyMuPDF / Gemini Vision / Tesseract OCR.
- `POST /investigations` — Runs the Bill Investigation Agent + Deterministic Calculation Engine. Accepts `bill_upload_id`, `demo_bill_id`, `override_fields`, `complaint_text`, and `input_channel` (`text` | `voice`).
- `GET /investigations` — Lists investigation history ordered newest first.
- `GET /investigations/{id}` — Returns complete investigation details, calculation trace, discrepancy items, limitations, regulatory sources, and complaint draft.
- `PATCH /investigations/{id}/complaint` — Updates complaint subject/recipient/body and records explicit consumer approval (`consumer_approved: true`).
- `GET /investigations/{id}/report.pdf` — Generates and streams the downloadable PDF Evidence Report.

## Regulatory Intelligence & Admin Endpoints

- `GET /regulatory/sources` — Lists monitored regulatory/DISCO sources.
- `GET /regulatory/documents` — Lists collected regulatory documents with SHA-256 hashes and processing status.
- `GET /regulatory/rules` — Lists versioned tariff rules (`verified`, `pending_review`, `conflicted`, `rejected`).
- `POST /admin/sources` — Registers a new monitored regulatory source.
- `POST /admin/sources/{id}/scan` — Triggers a live HTTP/HTML/PDF scan for a source.
- `POST /admin/sources/scan-all` — Scans all monitoring-enabled sources.
- `POST /admin/rules/{id}/review` — Approves, rejects, or marks a candidate rule conflicted (with automatic overlap conflict check).
- `GET /admin/activity` — Returns audit log entries for regulatory scans, reviews, and investigations.
