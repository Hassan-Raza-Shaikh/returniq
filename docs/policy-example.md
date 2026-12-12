# Example Versioned Return Policy (`Zayra Apparel & Footwear`)

ReturnIQ evaluates cases deterministically against the merchant's active `return_policies` JSON configuration (`version >= 1`). Historical cases retain the `policy_version` under which they were evaluated.

```json
{
  "return_window_days": 7,
  "exchange_window_days": 7,
  "sale_clearance_eligible": false,
  "damaged_item_requires_evidence": true,
  "wrong_item_requires_fulfilment_verification": true,
  "used_or_opened_item_eligible": false,
  "cod_refund_method": "Bank transfer / JazzCash / Easypaisa IBAN verification required",
  "manual_inspection_required_for_damage": true,
  "shipping_charge_refundable_on_merchant_fault": true,
  "shipping_charge_refundable_on_customer_preference": false
}
```

## Policy Outcomes
- `ELIGIBLE` — All deterministic rules passed.
- `INELIGIBLE` — Hard policy rule failed (e.g., outside 7-day window, clearance item).
- `NEEDS_REVIEW` — Ambiguity or manual condition required (e.g., missing fulfilment variant log, manual damage inspection required, no active policy). **Never treated as approval.**
- `INSUFFICIENT_INFORMATION` — Required verification data missing (e.g., unlinked order, missing delivery timestamp, missing damage photo). **Never treated as approval.**
