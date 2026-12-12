"""Operational cost calculation helpers using Decimal (no floating-point)."""

from decimal import Decimal
from app.models.entities import CaseCost, OPERATIONAL_COST_TYPES
from app.schemas.schemas import CostSummaryOut


def compute_cost_summary(costs: list[CaseCost]) -> CostSummaryOut:
    """Calculate operational case cost and display refund/replacement separately.

    Formula: Recorded operational case cost = reverse_shipping + repackaging_handling + damage_write_off + other_cost
    Missing cost components remain None (unknown/not recorded) rather than assuming zero certainty.
    """
    totals: dict[str, Decimal] = {}
    for c in costs:
        amt = Decimal(str(c.amount))
        totals[c.cost_type] = totals.get(c.cost_type, Decimal("0.00")) + amt

    operational_total = sum(
        (totals.get(ctype, Decimal("0.00")) for ctype in OPERATIONAL_COST_TYPES),
        Decimal("0.00"),
    )
    has_operational = any(ctype in totals for ctype in OPERATIONAL_COST_TYPES)

    return CostSummaryOut(
        operational_case_cost=operational_total.quantize(Decimal("0.01")),
        forward_shipping=totals["forward_shipping"].quantize(Decimal("0.01")) if "forward_shipping" in totals else None,
        reverse_shipping=totals["reverse_shipping"].quantize(Decimal("0.01")) if "reverse_shipping" in totals else None,
        repackaging_handling=totals["repackaging_handling"].quantize(Decimal("0.01")) if "repackaging_handling" in totals else None,
        damage_write_off=totals["damage_write_off"].quantize(Decimal("0.01")) if "damage_write_off" in totals else None,
        cod_fee=totals["cod_fee"].quantize(Decimal("0.01")) if "cod_fee" in totals else None,
        other_cost=totals["other_cost"].quantize(Decimal("0.01")) if "other_cost" in totals else None,
        refund_amount=totals["refund_amount"].quantize(Decimal("0.01")) if "refund_amount" in totals else None,
        replacement_cost=totals["replacement_cost"].quantize(Decimal("0.01")) if "replacement_cost" in totals else None,
        has_recorded_operational_costs=has_operational,
    )
