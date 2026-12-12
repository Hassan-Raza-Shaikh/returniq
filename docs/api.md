# ReturnIQ API Reference

All endpoints except `POST /auth/login` and `GET /health` require `Authorization: Bearer <token>` and enforce `shop_id` tenant scoping.

## Authentication
- `POST /auth/login` — Authenticate staff/admin user and receive JWT + user profile.
- `GET /auth/me` — Get current authenticated user profile.
- `GET /auth/staff` — List staff/admin accounts within the caller's shop.

## Orders
- `GET /orders?q=...&order_number=...&phone=...&customer_name=...` — Search orders with match state (`MATCHED`, `MULTIPLE_CANDIDATES`, `NO_MATCH`, `MANUAL_CONFIRMATION_REQUIRED`) and duplicate case detection.
- `GET /orders/{id}` — Retrieve verified order header, customer (masked phone), line items, and packing/fulfilment events.

## Complaint Interpretation
- `POST /complaints/interpret` — Classify complaint into controlled taxonomy, extract fields (with strict Pydantic schema validation), and return candidate order matches. Does not commit state.

## Cases & Workflow
- `POST /cases` — Create case from staff-reviewed extraction and optional verified order.
- `GET /cases` — Filter cases by `status`, `category`, `assignee`, `start_date`, `end_date`.
- `GET /cases/{id}` — Retrieve complete case workspace (order, items, fulfilment events, messages, policy result, resolutions, costs, cost summary, evidence, allowed transitions, audit timeline).
- `POST /cases/{id}/match-order` — Link a verified order after explicit staff confirmation.
- `POST /cases/{id}/evaluate-policy` — Run deterministic policy evaluation and persist rule-by-rule evidence.
- `POST /cases/{id}/propose-resolution` — Create proposed action and polite customer-language draft grounded in policy results.
- `POST /cases/{id}/approve-resolution` — Record human decision (`APPROVED`, `EDITED_AND_APPROVED`, `REQUEST_INFO`, `REJECTED`). Financial refund actions require `admin` role.
- `POST /cases/{id}/request-information` — Transition to `NEEDS_INFORMATION` and record outbound info request.
- `POST /cases/{id}/status` — Execute validated lifecycle transition and append `case_events` audit entry.
- `POST /cases/{id}/costs` — Record a non-negative `NUMERIC(12,2)` cost entry (`refund_amount` requires `admin` role).
- `POST /cases/{id}/evidence` — Upload private evidence image/audio for staff inspection.
- `GET /cases/{id}/evidence/{file_id}` — Authenticated private evidence download.

## Policies (Versioned)
- `GET /policies` — List all policy versions for the shop.
- `GET /policies/active` — Retrieve currently active policy.
- `POST /policies` — Admin-only: publish a new policy version without rewriting historical decision records.

## Analytics
- `GET /analytics/summary` — Operational summary, cohort return-request rate with explicit denominator, and operational cost totals.
- `GET /analytics/returns` — Breakdown by category, product/variant, channel, courier, outcome distribution, and repeat complaint patterns.
