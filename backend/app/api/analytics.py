"""Database-backed analytics endpoints with explicit denominators and date ranges."""

from datetime import datetime, timezone
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.db.session import get_db
from app.models.entities import Case, CaseCost, Order, OrderItem, ProductVariant, User
from app.schemas.schemas import (
    AnalyticsReturnsOut,
    AnalyticsSummaryOut,
    CaseListItemOut,
    CategoryStat,
    ChannelStat,
    CourierStat,
    OutcomeStat,
    ProductVariantStat,
)
from app.services.audit_service import mask_phone
from app.services.auth_service import get_current_user
from app.services.cost_service import compute_cost_summary

router = APIRouter(prefix="/analytics", tags=["analytics"])

RETURN_CASE_CATEGORIES = {
    "WRONG_ITEM_OR_VARIANT",
    "DAMAGED_ITEM",
    "SIZE_EXCHANGE_REQUEST",
    "PRODUCT_NOT_AS_DESCRIBED",
    "MISSING_ITEM",
    "RETURN_REQUEST",
}


def _parse_range(start_date: str | None, end_date: str | None) -> tuple[datetime | None, datetime | None, str]:
    sd = None
    ed = None
    if start_date:
        try:
            sd = datetime.fromisoformat(start_date).replace(tzinfo=timezone.utc)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_date (expected YYYY-MM-DD).")
    if end_date:
        try:
            ed = datetime.fromisoformat(end_date).replace(hour=23, minute=59, second=59, tzinfo=timezone.utc)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end_date (expected YYYY-MM-DD).")

    if sd and ed:
        label = f"{start_date} to {end_date}"
    elif sd:
        label = f"From {start_date}"
    elif ed:
        label = f"Up to {end_date}"
    else:
        label = "All recorded demo dates"
    return sd, ed, label


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


@router.get("/summary", response_model=AnalyticsSummaryOut)
def analytics_summary(
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sd, ed, label = _parse_range(start_date, end_date)
    shop_id = current_user.shop_id

    cases_q = (
        db.query(Case)
        .options(
            joinedload(Case.customer),
            joinedload(Case.order),
            joinedload(Case.assignee),
            joinedload(Case.costs),
        )
        .filter(Case.shop_id == shop_id)
    )
    if sd:
        cases_q = cases_q.filter(Case.created_at >= sd)
    if ed:
        cases_q = cases_q.filter(Case.created_at <= ed)

    cases = cases_q.order_by(Case.created_at.desc()).all()

    open_statuses = {
        "NEW", "NEEDS_ORDER_MATCH", "NEEDS_INFORMATION", "UNDER_REVIEW",
        "AWAITING_APPROVAL", "APPROVED", "IN_RETURN_TRANSIT",
        "ITEM_RECEIVED", "INSPECTION_REQUIRED", "RESOLUTION_IN_PROGRESS",
    }
    open_cases = sum(1 for c in cases if c.status in open_statuses)
    awaiting_approval = sum(1 for c in cases if c.status == "AWAITING_APPROVAL")
    awaiting_info = sum(1 for c in cases if c.status in ("NEEDS_INFORMATION", "NEEDS_ORDER_MATCH"))
    resolved_in_range = sum(1 for c in cases if c.status in ("RESOLVED", "CLOSED"))

    # Delivered orders cohort
    orders_q = db.query(Order).filter(Order.shop_id == shop_id, Order.status == "DELIVERED")
    if sd:
        orders_q = orders_q.filter(Order.placed_at >= sd)
    if ed:
        orders_q = orders_q.filter(Order.placed_at <= ed)
    delivered_orders = orders_q.all()
    delivered_count = len(delivered_orders)

    orders_with_return = len({
        c.order_id for c in cases
        if c.order_id and c.category in RETURN_CASE_CATEGORIES
    })
    return_rate_pct = (
        (Decimal(orders_with_return) / Decimal(delivered_count) * Decimal("100")).quantize(Decimal("0.01"))
        if delivered_count > 0
        else Decimal("0.00")
    )

    # Avg resolution time in hours
    res_hours: list[float] = []
    for c in cases:
        if c.closed_at:
            diff = (_ensure_utc(c.closed_at) - _ensure_utc(c.created_at)).total_seconds() / 3600.0
            res_hours.append(max(0.0, diff))
    avg_res_hours = (
        Decimal(str(round(sum(res_hours) / len(res_hours), 2)))
        if res_hours
        else None
    )

    # Manual review %
    manual_count = sum(
        1 for c in cases
        if (c.policy_result_json or {}).get("eligibility") in ("NEEDS_REVIEW", "INSUFFICIENT_INFORMATION")
        or (c.extracted_json or {}).get("needs_human_review")
    )
    manual_pct = (
        (Decimal(manual_count) / Decimal(len(cases)) * Decimal("100")).quantize(Decimal("0.01"))
        if cases
        else Decimal("0.00")
    )

    # Costs and category breakdown
    total_op = Decimal("0.00")
    total_refund = Decimal("0.00")
    total_replacement = Decimal("0.00")
    cat_map: dict[str, dict] = {}

    for c in cases:
        csum = compute_cost_summary(c.costs)
        total_op += csum.operational_case_cost
        if csum.refund_amount:
            total_refund += csum.refund_amount
        if csum.replacement_cost:
            total_replacement += csum.replacement_cost

        entry = cat_map.setdefault(c.category, {"count": 0, "op_cost": Decimal("0.00")})
        entry["count"] += 1
        entry["op_cost"] += csum.operational_case_cost

    cat_stats = sorted(
        [
            CategoryStat(
                category=k,
                count=v["count"],
                operational_cost=v["op_cost"].quantize(Decimal("0.01")),
            )
            for k, v in cat_map.items()
        ],
        key=lambda x: x.count,
        reverse=True,
    )

    recent = []
    for c in cases[:6]:
        csum = compute_cost_summary(c.costs)
        recent.append(
            CaseListItemOut(
                id=c.id,
                case_reference=c.case_reference,
                customer_name=c.customer.name if c.customer else None,
                masked_phone=mask_phone(c.customer.phone) if c.customer else None,
                category=c.category,
                summary=c.summary,
                status=c.status,
                priority=c.priority,
                order_id=c.order_id,
                order_number=c.order.order_number if c.order else None,
                assignee_name=c.assignee.name if c.assignee else None,
                eligibility=(c.policy_result_json or {}).get("eligibility") if c.policy_result_json else None,
                operational_cost=csum.operational_case_cost if csum.has_recorded_operational_costs else None,
                created_at=c.created_at,
                closed_at=c.closed_at,
            )
        )

    return AnalyticsSummaryOut(
        date_range_label=label,
        start_date=start_date,
        end_date=end_date,
        open_cases=open_cases,
        awaiting_approval_cases=awaiting_approval,
        awaiting_info_cases=awaiting_info,
        resolved_cases_in_range=resolved_in_range,
        total_cases_in_range=len(cases),
        delivered_orders_in_cohort=delivered_count,
        orders_with_return_request=orders_with_return,
        return_request_rate_pct=return_rate_pct,
        avg_resolution_hours=avg_res_hours,
        manual_review_percentage=manual_pct,
        total_operational_cost=total_op.quantize(Decimal("0.01")),
        total_refund_amount=total_refund.quantize(Decimal("0.01")),
        total_replacement_cost=total_replacement.quantize(Decimal("0.01")),
        cases_by_category=cat_stats,
        recent_cases=recent,
    )


@router.get("/returns", response_model=AnalyticsReturnsOut)
def analytics_returns(
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sd, ed, label = _parse_range(start_date, end_date)
    cases_q = (
        db.query(Case)
        .options(
            joinedload(Case.customer),
            joinedload(Case.order)
            .joinedload(Order.items)
            .joinedload(OrderItem.variant)
            .joinedload(ProductVariant.product),
            joinedload(Case.costs),
        )
        .filter(Case.shop_id == current_user.shop_id)
    )
    if sd:
        cases_q = cases_q.filter(Case.created_at >= sd)
    if ed:
        cases_q = cases_q.filter(Case.created_at <= ed)

    cases = cases_q.all()

    cat_map: dict[str, dict] = {}
    pv_map: dict[str, ProductVariantStat] = {}
    chan_map: dict[str, int] = {}
    courier_map: dict[str, int] = {}
    outcome_map: dict[str, int] = {}
    cust_map: dict[str, dict] = {}

    for c in cases:
        csum = compute_cost_summary(c.costs)
        ce = cat_map.setdefault(c.category, {"count": 0, "op_cost": Decimal("0.00")})
        ce["count"] += 1
        ce["op_cost"] += csum.operational_case_cost

        outcome_map[c.status] = outcome_map.get(c.status, 0) + 1

        if c.order:
            chan_map[c.order.channel] = chan_map.get(c.order.channel, 0) + 1
            if c.order.courier:
                courier_map[c.order.courier] = courier_map.get(c.order.courier, 0) + 1
            for item in c.order.items:
                v = item.variant
                p = v.product if v else None
                if v and p:
                    if v.sku not in pv_map:
                        pv_map[v.sku] = ProductVariantStat(
                            product_name=p.name,
                            size=v.size,
                            colour=v.colour,
                            sku=v.sku,
                            case_count=0,
                        )
                    pv_map[v.sku].case_count += 1

        if c.customer:
            cm = cust_map.setdefault(
                c.customer.id,
                {"customer_name": c.customer.name, "masked_phone": mask_phone(c.customer.phone), "case_count": 0},
            )
            cm["case_count"] += 1

    repeat_customers = sorted(
        [v for v in cust_map.values() if v["case_count"] >= 2],
        key=lambda x: x["case_count"],
        reverse=True,
    )

    return AnalyticsReturnsOut(
        date_range_label=label,
        cases_by_category=sorted(
            [
                CategoryStat(category=k, count=v["count"], operational_cost=v["op_cost"].quantize(Decimal("0.01")))
                for k, v in cat_map.items()
            ],
            key=lambda x: x.count,
            reverse=True,
        ),
        by_product_variant=sorted(pv_map.values(), key=lambda x: x.case_count, reverse=True),
        by_channel=[ChannelStat(channel=k, count=v) for k, v in sorted(chan_map.items(), key=lambda i: i[1], reverse=True)],
        by_courier=[CourierStat(courier=k, count=v) for k, v in sorted(courier_map.items(), key=lambda i: i[1], reverse=True)],
        outcome_distribution=[OutcomeStat(status=k, count=v) for k, v in sorted(outcome_map.items(), key=lambda i: i[1], reverse=True)],
        repeat_complaint_customers=repeat_customers,
    )
