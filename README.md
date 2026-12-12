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

## 60-Second Live Demo
The app opens on **Resolve a complaint**: one screen, three clicks, human approval kept.

**Before you go on stage**
1. Start the app (`./start_demo.sh` or `start_demo.bat`) and open http://127.0.0.1:8000.
2. Click **Bilal Ahmed — Support Staff** on the sign-in screen (one click, no typing).
3. Click **Reset demo data** (top right) and click it again to confirm. This deletes every practice case, so there are no duplicate-case warnings and case numbers start fresh. Your sign-in stays valid.
   - Without the browser: stop the server, run `python -m data.seed_demo_data` from the repo root, start it again.

**On stage (about 45 seconds)**
1. **Wrong size sent** is already selected (Roman Urdu WhatsApp message about order ZAY-1011).
2. Click **Analyze complaint**. Four steps tick off on the right:
   understands the message (L ordered, M received) → finds order ZAY-1011 → our own packing record says **M**, so the claim is confirmed → 6 policy checks pass → reply drafted in Roman Urdu.
3. Point at **Your decision**: "Nothing is sent until a person approves." Click **Approve exchange & send**.
4. The **audit trail** appears: every step, who did it, and why.

**If you have 15 more seconds:** click **Scam attempt** → **Analyze complaint**. The message tries to force a refund; it is flagged, nothing is refunded, and **Reject & send** is the suggested button.

Other scenario: **Damaged item** shows the AI asking for a photo instead of guessing.

The full workspace (Dashboard, Inbox, case detail, costs, analytics, policy editor) is still in the top navigation for Q&A.

---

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
