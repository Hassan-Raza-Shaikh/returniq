"""Deterministic policy and decision engine.

AI may explain policy results, but eligibility is calculated strictly by
backend rules using verified order facts and versioned merchant policy.
NEEDS_REVIEW and INSUFFICIENT_INFORMATION must never be treated as approval.
"""

from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models.entities import Case, ProductVariant, ReturnPolicy
from app.schemas.schemas import PolicyEvaluationResult, RuleCheckResult


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def get_active_policy(db: Session, shop_id: str) -> ReturnPolicy | None:
    return (
        db.query(ReturnPolicy)
        .filter(ReturnPolicy.shop_id == shop_id, ReturnPolicy.is_active.is_(True))
        .order_by(ReturnPolicy.version.desc())
        .first()
    )


def evaluate_case_policy(
    db: Session,
    case: Case,
    reference_now: datetime | None = None,
) -> PolicyEvaluationResult:
    """Evaluate a case deterministically against the shop's active ReturnPolicy."""
    now = _ensure_utc(reference_now or datetime.now(timezone.utc))
    rules_checked: list[RuleCheckResult] = []
    reason_codes: list[str] = []

    policy = get_active_policy(db, case.shop_id)
    if not policy:
        rules_checked.append(
            RuleCheckResult(
                rule="active_policy_exists",
                result="UNKNOWN",
                evidence="No active return policy configured for this shop; ReturnIQ will not invent rules.",
            )
        )
        return PolicyEvaluationResult(
            eligibility="NEEDS_REVIEW",
            policy_version=None,
            rules_checked=rules_checked,
            reason_codes=["NO_ACTIVE_POLICY"],
            next_action="MANUAL_POLICY_REVIEW",
            evaluated_at=now,
        )

    cfg = policy.policy_json or {}
    rules_checked.append(
        RuleCheckResult(
            rule="active_policy_exists",
            result="PASS",
            evidence=f"Evaluated against merchant policy v{policy.version}.",
        )
    )

    order = case.order
    if not order:
        rules_checked.append(
            RuleCheckResult(
                rule="verified_order_linked",
                result="UNKNOWN",
                evidence="No verified order is linked to this case.",
            )
        )
        return PolicyEvaluationResult(
            eligibility="INSUFFICIENT_INFORMATION",
            policy_version=policy.version,
            rules_checked=rules_checked,
            reason_codes=["ORDER_NOT_LINKED"],
            next_action="REQUEST_ORDER_NUMBER_OR_PHONE",
            evaluated_at=now,
        )

    rules_checked.append(
        RuleCheckResult(
            rule="verified_order_linked",
            result="PASS",
            evidence=f"Linked to verified order {order.order_number} (status={order.status}, payment={order.payment_method}).",
        )
    )

    category = case.category

    # Handle delivery delay / COD cancellation separately from post-delivery returns
    if category == "DELIVERY_DELAY":
        if order.status == "DELIVERED" and order.delivered_at:
            rules_checked.append(
                RuleCheckResult(
                    rule="delivery_status_check",
                    result="PASS",
                    evidence=f"Order shows DELIVERED at { _ensure_utc(order.delivered_at).date().isoformat() } via {order.courier or 'recorded courier'}.",
                )
            )
            return PolicyEvaluationResult(
                eligibility="NEEDS_REVIEW",
                policy_version=policy.version,
                rules_checked=rules_checked,
                reason_codes=["ORDER_MARKED_DELIVERED_DISPUTE"],
                next_action="VERIFY_COURIER_POD_WITH_CUSTOMER",
                evaluated_at=now,
            )
        if order.status in ("PLACED", "IN_TRANSIT"):
            days_in_transit = (now - _ensure_utc(order.placed_at)).days
            rules_checked.append(
                RuleCheckResult(
                    rule="delivery_status_check",
                    result="PASS",
                    evidence=f"Order status is {order.status} ({days_in_transit} days since placed; courier={order.courier or 'Unknown'}).",
                )
            )
            return PolicyEvaluationResult(
                eligibility="ELIGIBLE",
                policy_version=policy.version,
                rules_checked=rules_checked,
                reason_codes=["IN_TRANSIT_DELAY_CHECK"],
                next_action="SHARE_COURIER_TRACKING_UPDATE",
                evaluated_at=now,
            )

    if category == "COD_REFUSAL_OR_CANCELLATION":
        rules_checked.append(
            RuleCheckResult(
                rule="cod_cancellation_status",
                result="PASS" if order.status in ("PLACED", "IN_TRANSIT", "CANCELLED") else "NEEDS_REVIEW" if False else "UNKNOWN",
                evidence=f"Order status is {order.status}; payment method is {order.payment_method}. Record reason without assuming fraud.",
            )
        )
        return PolicyEvaluationResult(
            eligibility="NEEDS_REVIEW",
            policy_version=policy.version,
            rules_checked=rules_checked,
            reason_codes=["COD_REFUSAL_LOGGED"],
            next_action="RECORD_REFUSAL_REASON_AND_CONFIRM_STATUS",
            evaluated_at=now,
        )

    if category == "REFUND_STATUS":
        rules_checked.append(
            RuleCheckResult(
                rule="refund_status_lookup",
                result="UNKNOWN",
                evidence=f"Order status is {order.status} ({order.payment_method}). Staff must verify existing refund transaction record.",
            )
        )
        return PolicyEvaluationResult(
            eligibility="NEEDS_REVIEW",
            policy_version=policy.version,
            rules_checked=rules_checked,
            reason_codes=["REFUND_RECORD_CHECK_REQUIRED"],
            next_action="VERIFY_REFUND_LEDGER_AND_UPDATE_CUSTOMER",
            evaluated_at=now,
        )

    # Post-delivery categories require delivered_at timestamp
    if not order.delivered_at or order.status != "DELIVERED":
        rules_checked.append(
            RuleCheckResult(
                rule="delivery_timestamp_present",
                result="UNKNOWN",
                evidence=f"Order status is {order.status} and delivered_at timestamp is missing; cannot calculate return/exchange window.",
            )
        )
        return PolicyEvaluationResult(
            eligibility="INSUFFICIENT_INFORMATION",
            policy_version=policy.version,
            rules_checked=rules_checked,
            reason_codes=["DELIVERY_DATE_MISSING"],
            next_action="VERIFY_DELIVERY_TIMESTAMP",
            evaluated_at=now,
        )

    delivered_utc = _ensure_utc(order.delivered_at)
    days_since_delivery = max(0, (now - delivered_utc).days)

    is_exchange = category in ("SIZE_EXCHANGE_REQUEST", "WRONG_ITEM_OR_VARIANT")
    window_key = "exchange_window_days" if is_exchange else "return_window_days"
    window_days = int(cfg.get(window_key, 7))
    window_rule_name = "exchange_window" if is_exchange else "return_window"

    if days_since_delivery <= window_days:
        rules_checked.append(
            RuleCheckResult(
                rule=window_rule_name,
                result="PASS",
                evidence=f"Delivered {days_since_delivery} days ago; configured {window_rule_name.replace('_', ' ')} is {window_days} days.",
            )
        )
    else:
        rules_checked.append(
            RuleCheckResult(
                rule=window_rule_name,
                result="FAIL",
                evidence=f"Delivered {days_since_delivery} days ago; exceeds configured {window_rule_name.replace('_', ' ')} of {window_days} days.",
            )
        )
        reason_codes.append("OUTSIDE_POLICY_WINDOW")

    # Clearance / sale item check
    clearance_items = [item for item in order.items if item.is_clearance]
    sale_eligible = bool(cfg.get("sale_clearance_eligible", False))
    if clearance_items and not sale_eligible:
        rules_checked.append(
            RuleCheckResult(
                rule="clearance_item_eligibility",
                result="FAIL",
                evidence="Order contains clearance/sale item(s) and store policy marks clearance items non-returnable.",
            )
        )
        reason_codes.append("CLEARANCE_ITEM_INELIGIBLE")
    else:
        rules_checked.append(
            RuleCheckResult(
                rule="clearance_item_eligibility",
                result="PASS",
                evidence="No ineligible clearance restriction triggered.",
            )
        )

    # Wrong item / variant fulfilment verification
    if category == "WRONG_ITEM_OR_VARIANT":
        requires_verif = bool(cfg.get("wrong_item_requires_fulfilment_verification", True))
        packed_events = [
            ev for ev in order.fulfilment_events
            if ev.recorded_variant_id is not None
        ]
        if not packed_events:
            rules_checked.append(
                RuleCheckResult(
                    rule="variant_mismatch",
                    result="UNKNOWN",
                    evidence="Fulfilment variant has not been recorded in packing/dispatch logs.",
                )
            )
            reason_codes.append("FULFILMENT_DETAILS_MISSING")
        else:
            ordered_variant_ids = {item.variant_id for item in order.items}
            mismatches = [
                ev for ev in packed_events if ev.recorded_variant_id not in ordered_variant_ids
            ]
            if mismatches:
                rec_v = mismatches[0].recorded_variant
                rec_desc = f"{rec_v.size}/{rec_v.colour}" if rec_v else mismatches[0].recorded_variant_id
                rules_checked.append(
                    RuleCheckResult(
                        rule="variant_mismatch",
                        result="PASS",
                        evidence=f"Fulfilment record confirms packed variant ({rec_desc}) differs from ordered item.",
                    )
                )
            else:
                rules_checked.append(
                    RuleCheckResult(
                        rule="variant_mismatch",
                        result="FAIL" if requires_verif else "UNKNOWN",
                        evidence="Fulfilment record shows packed variant matches the ordered variant; requires manual review as size-exchange claim.",
                    )
                )
                reason_codes.append("FULFILMENT_SHOWS_ORDERED_VARIANT")

    # Stock check for exchange requests
    if is_exchange and order.items:
        extracted = case.extracted_json or {}
        first_item = order.items[0]
        target_size = extracted.get("ordered_variant_claim")
        if not target_size and category == "WRONG_ITEM_OR_VARIANT" and first_item.variant:
            target_size = first_item.variant.size
        if target_size and first_item.variant:
            target_variants = (
                db.query(ProductVariant)
                .filter(
                    ProductVariant.product_id == first_item.variant.product_id,
                    ProductVariant.size == str(target_size).upper(),
                )
                .all()
            )
            if not target_variants:
                # try case-insensitive match
                all_prod_variants = (
                    db.query(ProductVariant)
                    .filter(ProductVariant.product_id == first_item.variant.product_id)
                    .all()
                )
                target_variants = [
                    v for v in all_prod_variants if v.size.lower() == str(target_size).lower()
                ]
            if target_variants:
                total_stock = sum(v.stock_qty for v in target_variants)
                if total_stock > 0:
                    rules_checked.append(
                        RuleCheckResult(
                            rule="exchange_stock_availability",
                            result="PASS",
                            evidence=f"Requested size '{target_size}' has {total_stock} unit(s) available in stock.",
                        )
                    )
                else:
                    rules_checked.append(
                        RuleCheckResult(
                            rule="exchange_stock_availability",
                            result="FAIL",
                            evidence=f"Requested size '{target_size}' is currently out of stock (0 units).",
                        )
                    )
                    reason_codes.append("EXCHANGE_VARIANT_OUT_OF_STOCK")
            else:
                rules_checked.append(
                    RuleCheckResult(
                        rule="exchange_stock_availability",
                        result="UNKNOWN",
                        evidence=f"Could not find variant matching requested size '{target_size}' in catalogue.",
                    )
                )
                reason_codes.append("REQUESTED_VARIANT_UNCONFIRMED")
        else:
            rules_checked.append(
                RuleCheckResult(
                    rule="exchange_stock_availability",
                    result="UNKNOWN",
                    evidence="Target exchange size not specified or extracted yet.",
                )
            )
            reason_codes.append("TARGET_SIZE_UNSPECIFIED")

    # Damaged item evidence & manual inspection
    if category == "DAMAGED_ITEM":
        if bool(cfg.get("damaged_item_requires_evidence", True)):
            if len(case.evidence_files) > 0:
                rules_checked.append(
                    RuleCheckResult(
                        rule="damage_evidence_attached",
                        result="PASS",
                        evidence=f"{len(case.evidence_files)} evidence file(s) attached for staff review.",
                    )
                )
            else:
                rules_checked.append(
                    RuleCheckResult(
                        rule="damage_evidence_attached",
                        result="UNKNOWN",
                        evidence="Policy requires photo/video evidence for damaged-item claims; none attached yet.",
                    )
                )
                reason_codes.append("DAMAGE_EVIDENCE_MISSING")
        if bool(cfg.get("manual_inspection_required_for_damage", True)):
            rules_checked.append(
                RuleCheckResult(
                    rule="manual_inspection_condition",
                    result="UNKNOWN",
                    evidence="Store policy requires human/warehouse inspection before approving damage refund/replacement.",
                )
            )
            reason_codes.append("MANUAL_INSPECTION_REQUIRED")

    # COD refund note
    if order.payment_method == "COD" and category in ("RETURN_REQUEST", "DAMAGED_ITEM"):
        rules_checked.append(
            RuleCheckResult(
                rule="cod_refund_process",
                result="PASS",
                evidence=f"COD order refund requires customer bank/wallet details per policy: {cfg.get('cod_refund_method', 'Bank transfer / JazzCash / Easypaisa')}.",
            )
        )

    # Determine final deterministic eligibility
    has_fail = any(r.result == "FAIL" for r in rules_checked)
    has_unknown = any(r.result == "UNKNOWN" for r in rules_checked)

    # Hard window/clearance failure -> INELIGIBLE
    hard_fail_codes = {"OUTSIDE_POLICY_WINDOW", "CLEARANCE_ITEM_INELIGIBLE"}
    if any(code in hard_fail_codes for code in reason_codes):
        return PolicyEvaluationResult(
            eligibility="INELIGIBLE",
            policy_version=policy.version,
            rules_checked=rules_checked,
            reason_codes=reason_codes,
            next_action="PROPOSE_POLICY_REJECTION_WITH_EVIDENCE",
            evaluated_at=now,
        )

    if "DAMAGE_EVIDENCE_MISSING" in reason_codes:
        return PolicyEvaluationResult(
            eligibility="INSUFFICIENT_INFORMATION",
            policy_version=policy.version,
            rules_checked=rules_checked,
            reason_codes=reason_codes,
            next_action="REQUEST_DAMAGE_EVIDENCE",
            evaluated_at=now,
        )

    if has_unknown or has_fail:
        next_act = "REQUEST_FULFILMENT_VERIFICATION" if "FULFILMENT_DETAILS_MISSING" in reason_codes else "STAFF_MANUAL_REVIEW"
        if "EXCHANGE_VARIANT_OUT_OF_STOCK" in reason_codes:
            next_act = "OFFER_ALTERNATIVE_OR_STORE_CREDIT"
        return PolicyEvaluationResult(
            eligibility="NEEDS_REVIEW",
            policy_version=policy.version,
            rules_checked=rules_checked,
            reason_codes=reason_codes or ["MANUAL_REVIEW_REQUIRED"],
            next_action=next_act,
            evaluated_at=now,
        )

    next_act = "PROPOSE_EXCHANGE_APPROVAL" if is_exchange else "PROPOSE_RETURN_APPROVAL"
    return PolicyEvaluationResult(
        eligibility="ELIGIBLE",
        policy_version=policy.version,
        rules_checked=rules_checked,
        reason_codes=["ALL_POLICY_CHECKS_PASSED"],
        next_action=next_act,
        evaluated_at=now,
    )
