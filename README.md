# Bill Wakeel — AI-Powered Utility Bill Investigation Platform

**DevFest Pakistan 2026 Buildathon — Theme: "Agents of Change"**

Bill Wakeel helps Pakistani electricity consumers understand confusing utility bills, detect potential calculation or tariff discrepancies against official regulatory rules, and prepare evidence-backed complaints for review and submission.

---

## Key Capabilities

1. **Two Cooperating AI Agents:**
   - **Regulatory Intelligence Agent** (`backend/app/agents/regulatory_agent/`): Monitors configured official portals (starting with **IESCO** & **NEPRA**), collects notices/PDFs, computes SHA-256 provenance hashes, extracts candidate tariff structures, detects effective-date overlaps/conflicts, and flags uncertain extractions for human admin review.
   - **Bill Investigation Agent** (`backend/app/agents/investigation_agent/`): Parses uploaded PDF/image bills (PyMuPDF, optional Tesseract OCR, or Gemini Vision), understands text or voice complaints, invokes structured backend tools, runs the deterministic Python calculation engine, explains results in simple language, and drafts formal complaints.
2. **Deterministic Python Calculation Engine** (`backend/app/calculation_engine/`):
   - Zero LLM arithmetic. Computes progressive/flat slabs, protected vs. unprotected tiers, Time-of-Use (Peak/Off-Peak), solar net-metering export credits, fixed charges, FPA, QTA, Electricity Duty, GST, and PTV Fee.
   - Evaluates bills against the tariff rule version active during the bill's historical billing period.
3. **Six Honest Investigation Outcomes:**
   - Confirmed Calculation Discrepancy
   - Potential Tariff or Regulatory Issue
   - Unusual Charge Requiring Verification
   - Consistent with Verified Rules
   - Insufficient Information
   - Possible Meter or Reading Issue
4. **Consumer Complaint & PDF Evidence Reports** (`backend/app/services/pdf_report.py`):
   - Editable formal complaint letter requiring explicit consumer approval.
   - Downloadable PDF Evidence Report with comparison tables, slab breakdown, regulatory source SHA-256 digests, and verified official channels (118, IESCO, NEPRA CMS `https://cms.nepra.org.pk`).

> **Demo Mode & Data Transparency:** All pre-seeded tariff rates and sample bills in development are explicitly labelled `DEMO / ILLUSTRATIVE`. Missing `GEMINI_API_KEY` or PostgreSQL never crashes the app—the system runs cleanly in Demo Fallback Mode with full deterministic verification.

---

## Project Structure

```text
bill-wakeel/
├── frontend/                  # Next.js 15 + React 19 + TypeScript + Tailwind CSS
├── backend/
│   ├── app/
│   │   ├── api/               # FastAPI v1 REST routes
│   │   ├── agents/            # Regulatory Intelligence & Bill Investigation Agents
│   │   ├── calculation_engine/# Pure Python deterministic tariff math & comparator
│   │   ├── document_processing/# PyMuPDF / OCR / Vision extractor & demo bill generator
│   │   ├── regulatory/        # Seed KB & verified complaint channels
│   │   ├── models/            # SQLAlchemy 2.0 ORM models
│   │   ├── schemas/           # Pydantic v2 schemas
│   │   ├── services/          # Storage abstraction & ReportLab PDF generator
│   │   └── main.py            # FastAPI entrypoint & background scheduler
│   ├── alembic/               # Database migrations (PostgreSQL & SQLite compatible)
│   └── tests/                 # Unit & API integration tests
├── docs/                      # ARCHITECTURE.md, IMPLEMENTATION_PLAN.md, API_DOCUMENTATION.md
├── .env.example
└── README.md
```

---

## Windows 11 Local Development Setup (PowerShell)

### 1. Configure Environment Variables
```powershell
Copy-Item .env.example .env
# Optional: edit .env to add GEMINI_API_KEY or a PostgreSQL DATABASE_URL.
# Without edits, the app runs immediately using local SQLite and Demo Fallback Mode.
```

### 2. Backend Setup (FastAPI + Python)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Run database migrations
.\.venv\Scripts\alembic.exe upgrade head

# Run automated tests
.\.venv\Scripts\pytest.exe -v

# Start FastAPI server
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
API docs will be available at `http://localhost:8000/docs`.

### 3. Frontend Setup (Next.js)
Open a second PowerShell terminal in the project root:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` in your browser.

---

## Adding PostgreSQL & Gemini Credentials Later

- **Gemini API:** Set `GEMINI_API_KEY=your_key` in `.env` and restart FastAPI. The status banner switches from Demo Fallback Mode to live `gemini_tools` mode, enabling Gemini multimodal bill extraction and tool-calling explanations.
- **PostgreSQL:** Set `DATABASE_URL=postgresql://user:password@localhost:5432/bill_wakeel` in `.env` and run `alembic upgrade head`.

---

## Buildathon Demonstration Workflow

1. Open `http://localhost:3000` and click **Investigate a Bill**.
2. Click **Download Sample PDF** on `[DEMO] IESCO Bill — Slab Overcharge Discrepancy (260 kWh)` and upload that PDF back into the dropzone (demonstrating real PyMuPDF extraction) — or click **Load Scenario** directly.
3. Click **Speak Complaint** (Web Speech API in Chrome/Edge) or enter text, then click **Run Bill Investigation**.
4. Inspect the **Confirmed Calculation Discrepancy** verdict, side-by-side table, slab bar chart, regulatory SHA-256 provenance, and limitations.
5. Edit & click **Approve Complaint Draft**, then click **Download PDF Evidence Report**.
6. Visit `/regulatory` and `/admin` to inspect historical tariff versions, run a live IESCO/NEPRA source scan, and approve/reject pending candidate rules.

---

## Cloud Deployment Notes (Free / Hobby Tier on Vercel)

You can deploy **both** the Next.js frontend and the FastAPI backend together in **one single Vercel project on the Free (Hobby) plan** using [vercel.json](vercel.json) (Vercel Services, currently in Beta on all plans):

1. Import your GitHub repo (`Mitul-Dial/Bill-Wakeel`) into Vercel (`vercel.com` → **Add New Project**). Keep the Root Directory as `./` (repo root).
2. In **Project Settings → Environment Variables**, add:
   - `GEMINI_API_KEY` = your Gemini API key (never commit it to Git)
   - `SECRET_KEY` = any random secret string
   - `ADMIN_REVIEW_TOKEN` = any random admin token
   - `NEXT_PUBLIC_API_URL` = `/api/v1`
   - *(Optional for persistent storage across cold starts)* `DATABASE_URL` = free Neon or Supabase PostgreSQL URL. Without `DATABASE_URL`, Vercel uses ephemeral `/tmp/bill_wakeel.db` SQLite for demo runs.
3. Click **Deploy**. Vercel routes `/api/*` to `backend/app/main.py` and `/*` to `frontend/`.
4. **Hobby Plan Limits to know:** Vercel Hobby limits request/response upload payloads to **4.5 MB** and resets `/tmp` files on cold starts. If you only need to submit the GitHub link for judging, local execution works out of the box, and deploying to Vercel gives judges a live URL too.
