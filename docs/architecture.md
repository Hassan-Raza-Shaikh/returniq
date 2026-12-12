# ReturnIQ Architecture

## Core Design Principle
**AI interprets and drafts. The backend verifies facts, evaluates policy, calculates costs, enforces permissions, and writes records. A human approves refunds, exchanges, pickups, and final customer commitments.**

The AI model has **no direct database-write authority**, cannot invent order details or store policies, and cannot execute operational commitments.

## End-to-End Request Flow
```
Customer complaint (Urdu / Roman Urdu / English / optional browser voice transcript)
        │
        ▼
  React + Tailwind UI (NewComplaint / Inbox / CaseDetail)
        │
        ▼
  FastAPI Intake API (/complaints/interpret)
        ├──► AI Extraction (Amazon Bedrock Converse API w/ PII masking,
        │                   or clearly labelled deterministic multilingual fallback)
        └──► Order Search (Tenant-scoped query in SQLAlchemy/PostgreSQL/SQLite)
        │
        ▼
  Staff Reviews & Edits Extraction + Confirms Order Match (POST /cases)
        │
        ▼
  Deterministic Policy Engine (POST /cases/{id}/evaluate-policy)
        - Loads active ReturnPolicy version
        - Verifies order delivery timestamp, window, clearance flag,
          fulfilment variant logs, stock, and damage evidence
        - Outputs ELIGIBLE | INELIGIBLE | NEEDS_REVIEW | INSUFFICIENT_INFORMATION
        │
        ▼
  Resolution Proposal & Draft Response (POST /cases/{id}/propose-resolution)
        │
        ▼
  Human Approval & RBAC Gate (POST /cases/{id}/approve-resolution)
        - Staff approves exchanges / info requests / rejections
        - Admin required for financial refund payouts & policy updates
        │
        ▼
  Validated Case Lifecycle + Immutable Audit Log (case_events)
        │
        ▼
  Cost Capture (Decimal NUMERIC) & Cohort Analytics (/analytics/summary, /analytics/returns)
```

## Security & Trust Controls
- **Tenant isolation:** Every query and endpoint filters strictly by `shop_id` from the authenticated JWT.
- **Role-based access control:** `admin` vs `staff` roles enforced in backend dependencies and approval handlers.
- **Prompt-injection hardening:** Customer messages are wrapped as untrusted input; injection phrases are flagged (`prompt_injection_detected=True`) and `needs_human_review` is locked `True`.
- **Private evidence storage:** Evidence uploads are stored outside public web roots and served only through authenticated, tenant-scoped endpoints (`GET /cases/{id}/evidence/{file_id}`).
- **Deterministic money math:** All currency figures use `NUMERIC(12,2)` and Python `Decimal`.
