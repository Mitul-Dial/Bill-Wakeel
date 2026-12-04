# Bill Wakeel

### AI-Powered Utility Bill Investigation & Consumer Assistance Platform

**Understand your bill. Verify the charges. Know your rights.**

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Visit%20Website-16A34A?style=for-the-badge)](https://bill-wakeel.vercel.app/)
[![GitHub Repository](https://img.shields.io/badge/GitHub-Repository-181717?style=for-the-badge&logo=github)](https://github.com/Mitul-Dial/Bill-Wakeel)

Bill Wakeel is an AI-powered consumer assistance platform built for Pakistani electricity consumers. It helps users investigate confusing electricity bills, identify potential tariff and calculation discrepancies, understand applicable regulatory rules, and prepare evidence-backed complaints.

Built for **DevFest Pakistan 2026 Buildathon — Agents of Change**.

---

## Overview

Electricity bills can be difficult to understand, especially when unexpected charges, tariff changes, taxes, or consumption slabs cause a sudden increase in the payable amount.

Bill Wakeel aims to make this process simpler.

Users can upload an electricity bill, describe their concern in everyday language, and receive an investigation based on extracted bill information and applicable tariff rules.

Instead of relying entirely on AI-generated calculations, Bill Wakeel combines AI-powered document understanding with a deterministic calculation engine to make its investigation process more transparent and traceable.

## How It Works

1. **Upload a Bill** — Upload an electricity bill in PDF or image format.
2. **Describe the Concern** — Explain the issue through text or voice.
3. **Extract Information** — Extract relevant billing details using document processing and AI.
4. **Investigate** — Retrieve applicable tariff rules and examine the bill.
5. **Calculate** — Independently calculate expected charges using a deterministic Python engine.
6. **Compare** — Identify potential differences between billed and calculated amounts.
7. **Generate Evidence** — Review the findings and generate a complaint draft and downloadable PDF report.

---

## Core Architecture

Bill Wakeel is built around two cooperating AI agents, supported by a deterministic calculation engine.

### 1. Regulatory Intelligence Agent

Responsible for collecting and organizing regulatory information from configured official sources.

Key responsibilities:

- Monitor relevant regulatory portals, including NEPRA and IESCO.
- Discover and process official notices and PDF documents.
- Extract tariff structures, adjustments, taxes, and effective dates.
- Convert extracted information into structured tariff rules.
- Maintain document provenance using SHA-256 hashes.
- Track historical tariff versions.
- Identify conflicting or uncertain extractions.
- Support human review before uncertain rules are approved.

### 2. Bill Investigation Agent

Responsible for understanding consumer complaints and investigating uploaded electricity bills.

Key responsibilities:

- Process uploaded PDF and image bills.
- Extract relevant billing information.
- Understand complaints submitted through text or voice.
- Retrieve applicable tariff rules.
- Invoke structured backend tools.
- Run the calculation engine.
- Compare actual and expected charges.
- Explain findings in understandable language.
- Prepare formal complaint drafts and evidence reports.

### 3. Deterministic Calculation Engine

Financial calculations are performed using Python rather than relying on an LLM to perform arithmetic.

The engine is designed to handle:

- Progressive and flat electricity consumption slabs.
- Protected and non-protected consumer categories.
- Time-of-Use tariffs.
- Peak and off-peak consumption.
- Fixed charges.
- Fuel Price Adjustments (FPA).
- Quarterly Tariff Adjustments (QTA).
- Applicable taxes and other charges.
- Solar net-metering export credits.
- Historical tariff rule selection.

Each investigation can retain its calculation inputs, applicable rule versions, and calculation breakdown for traceability.

---

## Key Features

| Feature | Description |
|---|---|
| Bill Analysis | Upload and extract information from electricity bills. |
| AI-Powered Investigation | Investigate consumer concerns using cooperating AI agents. |
| Tariff Verification | Compare billing information against applicable regulatory rules. |
| Calculation Breakdown | View transparent calculations and charge comparisons. |
| Voice & Text Input | Describe billing concerns naturally. |
| Regulatory Intelligence | Process and organize official regulatory documents. |
| Historical Rule Tracking | Preserve tariff versions and effective dates. |
| Complaint Generation | Prepare editable consumer complaint drafts. |
| PDF Evidence Reports | Download investigation findings and supporting calculations. |
| Admin Review | Review extracted regulatory information and candidate rules. |
| Demo Mode | Explore core functionality without requiring a Gemini API key. |

### Investigation Outcomes

Bill Wakeel distinguishes between six possible investigation outcomes:

- Confirmed Calculation Discrepancy
- Potential Tariff or Regulatory Issue
- Unusual Charge Requiring Verification
- Consistent with Verified Rules
- Insufficient Information
- Possible Meter or Reading Issue

The platform communicates uncertainty rather than automatically treating every unusual bill as incorrect.

---

## Technology Stack

### Frontend
- Next.js 15
- React 19
- TypeScript
- Tailwind CSS

### Backend
- Python
- FastAPI
- Pydantic
- SQLAlchemy 2.0

### AI & Document Processing
- Google Gemini API
- AI tool/function calling
- PyMuPDF
- OCR with optional Tesseract
- Document and image understanding

### Database & Storage
- PostgreSQL
- SQLite for local/demo fallback
- SQLAlchemy ORM
- Alembic migrations

### Reporting & Deployment
- ReportLab for PDF generation
- Vercel deployment

---

## Project Structure

```text
Bill-Wakeel/
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── features/
│   ├── hooks/
│   ├── lib/
│   ├── services/
│   └── public/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── agents/
│   │   │   ├── regulatory_agent/
│   │   │   └── investigation_agent/
│   │   ├── calculation_engine/
│   │   ├── document_processing/
│   │   ├── regulatory/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   │
│   ├── alembic/
│   ├── tests/
│   └── requirements.txt
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── IMPLEMENTATION_PLAN.md
│   └── API_DOCUMENTATION.md
│
├── .env.example
├── .gitignore
├── vercel.json
└── README.md
```

---

## Getting Started

Follow these instructions to run Bill Wakeel locally on Windows 11.

### Prerequisites

- Python 3.10+
- Node.js and npm
- Git
- Gemini API key (optional; required for live Gemini-powered functionality)
- PostgreSQL (optional; SQLite can be used for local/demo execution)

### 1. Clone the Repository

```bash
git clone https://github.com/Mitul-Dial/Bill-Wakeel.git
cd Bill-Wakeel
```

### 2. Configure Environment Variables

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Edit `.env` to configure your credentials when needed.

For example:

```env
GEMINI_API_KEY=your_gemini_api_key_here
DATABASE_URL=postgresql://user:password@localhost:5432/bill_wakeel
```

The application supports demo fallback behavior when live credentials are unavailable.

**Never commit your actual `.env` file or API keys.**

### 3. Set Up the Backend

Open a terminal in the project root:

```powershell
cd backend

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Run database migrations:

```powershell
python -m alembic upgrade head
```

Run backend tests:

```powershell
python -m pytest -v
```

Start the FastAPI server:

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

Backend API documentation:

http://localhost:8000/docs

### 4. Set Up the Frontend

Open a second terminal in the project root:

```powershell
cd frontend

npm install
npm run dev
```

Open the application:

http://localhost:3000

---

## Live Deployment

The application is deployed and accessible online.

**Live Website:** https://bill-wakeel.vercel.app/

**Source Code:** https://github.com/Mitul-Dial/Bill-Wakeel

---

## Demo Walkthrough

For a demonstration of the main investigation workflow:

1. Open the application.
2. Navigate to the bill investigation interface.
3. Download the provided sample IESCO electricity bill or select a demo scenario.
4. Upload the sample bill if using the upload workflow.
5. Describe the billing concern using text or voice.
6. Run the investigation.
7. Review the investigation outcome and calculation breakdown.
8. Inspect the regulatory references and supporting evidence.
9. Review the complaint draft.
10. Download the PDF evidence report.

The regulatory dashboard and administrative review interface provide additional insight into the regulatory intelligence workflow.

---

## Data Accuracy & Transparency

Bill Wakeel is designed around traceability and responsible investigation.

- AI-generated information is not automatically treated as verified regulatory data.
- Financial calculations are handled by deterministic backend logic.
- Regulatory rules are associated with their source documents and effective dates.
- Historical tariff versions are retained for applicable billing periods.
- Uncertain findings are clearly identified.
- Complaint drafts require consumer review and approval.

**Demo tariff values and sample scenarios are illustrative and should not be interpreted as official electricity tariffs.** Actual investigation accuracy depends on the availability and verification of applicable regulatory information.

---

## Future Scope

Potential areas for further development include:

- Support for additional electricity distribution companies across Pakistan.
- Expanded regulatory document coverage.
- More comprehensive historical tariff databases.
- Gas bill investigation through OGRA and relevant gas providers.
- Improved multilingual voice interaction.
- Additional consumer guidance and complaint workflows.

---

## Project Information

| | |
|---|---|
| Project | Bill Wakeel |
| Category | AI Agents / Consumer Protection |
| Domain | Utility Bill Investigation |
| Primary Region | Pakistan |
| Buildathon | DevFest Pakistan 2026 |
| Theme | Agents of Change |
| Deployment | Vercel |

---

## Contributing

Contributions, suggestions, and feedback are welcome.

If you find an issue or have an idea for improving Bill Wakeel, feel free to open a GitHub issue or submit a pull request.

---

## License

This project is available under the license specified in the repository.

---

**Bill Wakeel — Your Bill. Your Rights. Your Wakeel.**
