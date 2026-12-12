# ReturnIQ — AI-Assisted Returns, Complaints & Loss Management

ReturnIQ connects customer complaints (in **Urdu, Roman Urdu, and English**) to verified order records, versioned merchant return policies, deterministic eligibility checks, human-approved resolutions, operational case tracking, and return-related cost analytics.

> **Core Principle:** AI interprets and drafts. The backend verifies facts, evaluates policy, calculates costs, enforces permissions, and writes records. A human approves refunds, exchanges, pickups, and final customer commitments.

---

## Quick Start (Zero-Config Demo)

The project comes pre-configured with an automatic SQLite demo database, synthetic Pakistani e-commerce dataset (`data/seed_demo_data.py`), pre-built React frontend (`frontend/dist`), and a clearly labelled deterministic multilingual fallback when AWS Bedrock is not configured.

### 1. Create & Activate Virtual Environment + Install Backend Dependencies
```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r backend/requirements.txt
```

### 2. Run the Application (Single Command)
```bash
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Open **http://127.0.0.1:8000** in your browser.

*(Optional Frontend Dev Mode with hot reload)*:
```bash
cd frontend
npm install
npm run dev
```

### 3. Demo Login Credentials (Synthetic Data)
- **Store Owner / Admin:** `ayesha@zayra.pk` / `Admin@123` (Full access: policy editing, refund approvals, operational costs, analytics)
- **Support Staff:** `bilal@zayra.pk` / `Staff@123` (Complaint intake, order matching, exchange approvals, operational costs)
- **Tenant 2 Admin (for isolation testing):** `omar@khaas.pk` / `Admin@123`

---

## 3-Minute Demo Walkthrough
1. **Sign in** as `bilal@zayra.pk` (`Staff@123`).
2. Open **New Complaint** and click the **"Roman Urdu: Wrong Size (Demo Script)"** preset:
   > *"Mujhe medium size mila hai jabke maine large order kiya tha. Exchange karna hai."*
3. Click **Interpret Complaint** — observe Roman Urdu detection, `WRONG_ITEM_OR_VARIANT` extraction, and `NO_MATCH` order prompt.
4. Search `ZAY-1001` in Order Search, select Hamza Raza's order, and click **Create Case**.
5. In **Case Detail**, inspect the line items and missing fulfilment event, then click **Run Policy Engine** — observe deterministic `NEEDS_REVIEW` (`FULFILMENT_DETAILS_MISSING`).
6. Click **Generate Proposal & Draft**, edit the customer response, and click **Approve / Edit & Approve** with a reason.
7. Record a `reverse_shipping` cost (e.g., `PKR 250.00`), inspect the **Immutable Audit Timeline**, and open **Analytics** to see return-request rate denominators and cost attribution.

---

## Running Automated Tests
```bash
pytest backend/tests/test_returniq.py -v
```
Tests cover multilingual extraction, missing fulfilment `NEEDS_REVIEW`, confirmed mismatch `ELIGIBLE`, ambiguous multi-order phone matching, out-of-window & clearance exclusions, missing delivery dates, damaged-item evidence & inspection, prompt-injection flagging, strict `shop_id` tenant isolation, RBAC enforcement, invalid status transition rejection, and `Decimal` operational cost formulas.

---

## AWS Services Used
- **Amazon Bedrock**: multilingual complaint understanding (Urdu / Roman Urdu / English) via the `converse` API, with PII masking and strict schema validation.
- **Amazon S3**: private, SSE-encrypted storage for customer evidence photos and voice notes.

Setup takes about 10 minutes: see [docs/aws-setup.md](docs/aws-setup.md). `GET /health` reports `bedrock_configured` and `s3_configured`.

## Production PostgreSQL & Amazon Bedrock Configuration
Copy `.env.example` to `.env` and configure:
- `DATABASE_URL=postgresql://user:password@localhost:5432/returniq` (apply `backend/app/db/migrations/001_initial_schema.sql`)
- `S3_BUCKET` (stores evidence uploads in a private, encrypted S3 bucket)
- `AWS_REGION` & `BEDROCK_MODEL_ID` (enables Amazon Bedrock `converse()` extraction with automatic PII masking)
- `JWT_SECRET` (long random secret)

See [docs/architecture.md](docs/architecture.md), [docs/api.md](docs/api.md), and [docs/policy-example.md](docs/policy-example.md) for full details.
