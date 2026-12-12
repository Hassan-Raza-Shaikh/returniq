"""Strict Pydantic v2 schemas for ReturnIQ API and AI structured outputs."""

from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.entities import (
    CASE_STATUSES,
    COST_TYPES,
    ISSUE_CATEGORIES,
    PRIORITIES,
)

IssueCategoryLiteral = Literal[
    "WRONG_ITEM_OR_VARIANT",
    "DAMAGED_ITEM",
    "SIZE_EXCHANGE_REQUEST",
    "PRODUCT_NOT_AS_DESCRIBED",
    "MISSING_ITEM",
    "DELIVERY_DELAY",
    "COD_REFUSAL_OR_CANCELLATION",
    "RETURN_REQUEST",
    "REFUND_STATUS",
    "OTHER",
]

CaseStatusLiteral = Literal[
    "NEW",
    "NEEDS_ORDER_MATCH",
    "NEEDS_INFORMATION",
    "UNDER_REVIEW",
    "AWAITING_APPROVAL",
    "APPROVED",
    "IN_RETURN_TRANSIT",
    "ITEM_RECEIVED",
    "INSPECTION_REQUIRED",
    "RESOLUTION_IN_PROGRESS",
    "RESOLVED",
    "REJECTED",
    "CLOSED",
]

CostTypeLiteral = Literal[
    "forward_shipping",
    "reverse_shipping",
    "refund_amount",
    "replacement_cost",
    "repackaging_handling",
    "damage_write_off",
    "cod_fee",
    "other_cost",
]

PriorityLiteral = Literal["LOW", "NORMAL", "HIGH", "URGENT"]


# --- Auth ---

class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=200)
    password: str = Field(..., min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    shop_id: str
    shop_name: str
    name: str
    email: str
    role: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- AI Extraction ---

class ComplaintInterpretRequest(BaseModel):
    message_text: str = Field(..., min_length=2, max_length=4000)
    channel: str = Field(default="whatsapp", max_length=32)


class ComplaintExtraction(BaseModel):
    language: Literal["urdu", "roman_urdu", "english", "mixed"]
    summary: str = Field(..., min_length=3, max_length=500)
    issue_category: IssueCategoryLiteral
    sentiment: Literal["frustrated", "neutral", "polite", "urgent"]
    order_reference: str | None = None
    customer_name: str | None = None
    customer_phone: str | None = None
    mentioned_product: str | None = None
    ordered_variant_claim: str | None = None
    received_variant_claim: str | None = None
    requested_resolution: str | None = None
    missing_information: list[str] = Field(default_factory=list)
    needs_human_review: bool = True
    prompt_injection_detected: bool = False


class OrderCandidateOut(BaseModel):
    order_id: str
    order_number: str
    customer_id: str
    customer_name: str
    masked_phone: str
    placed_at: datetime
    delivered_at: datetime | None
    status: str
    payment_method: str
    channel: str
    courier: str | None
    product_summary: str
    match_reason: str


class OrderMatchResult(BaseModel):
    match_state: Literal[
        "MATCHED",
        "MULTIPLE_CANDIDATES",
        "NO_MATCH",
        "MANUAL_CONFIRMATION_REQUIRED",
    ]
    candidates: list[OrderCandidateOut] = Field(default_factory=list)
    duplicate_warning: str | None = None
    existing_case_id: str | None = None
    existing_case_reference: str | None = None


class ComplaintInterpretResponse(BaseModel):
    extraction: ComplaintExtraction
    ai_source: Literal["bedrock", "deterministic_fallback"]
    ai_notice: str
    order_match: OrderMatchResult


# --- Orders ---

class OrderItemOut(BaseModel):
    id: str
    variant_id: str
    product_id: str
    product_name: str
    product_sku: str
    variant_sku: str
    size: str
    colour: str
    quantity: int
    fulfilled_quantity: int
    unit_price: Decimal
    stock_qty: int
    is_clearance: bool


class FulfilmentEventOut(BaseModel):
    id: str
    order_item_id: str | None
    event_type: str
    recorded_variant_id: str | None
    recorded_size: str | None = None
    recorded_colour: str | None = None
    recorded_sku: str | None = None
    notes: str | None
    created_at: datetime


class OrderDetailOut(BaseModel):
    id: str
    shop_id: str
    order_number: str
    channel: str
    payment_method: str
    status: str
    courier: str | None
    placed_at: datetime
    delivered_at: datetime | None
    customer_id: str
    customer_name: str
    masked_phone: str
    items: list[OrderItemOut]
    fulfilment_events: list[FulfilmentEventOut]


# --- Policy Engine ---

class RuleCheckResult(BaseModel):
    rule: str
    result: Literal["PASS", "FAIL", "UNKNOWN"]
    evidence: str


class PolicyEvaluationResult(BaseModel):
    eligibility: Literal["ELIGIBLE", "INELIGIBLE", "NEEDS_REVIEW", "INSUFFICIENT_INFORMATION"]
    policy_version: int | None
    rules_checked: list[RuleCheckResult]
    reason_codes: list[str]
    next_action: str
    evaluated_at: datetime


class PolicyOut(BaseModel):
    id: str
    shop_id: str
    version: int
    policy_json: dict
    active_from: datetime
    is_active: bool


class PolicyCreateRequest(BaseModel):
    return_window_days: int = Field(..., ge=0, le=90)
    exchange_window_days: int = Field(..., ge=0, le=90)
    sale_clearance_eligible: bool
    damaged_item_requires_evidence: bool
    wrong_item_requires_fulfilment_verification: bool
    used_or_opened_item_eligible: bool
    cod_refund_method: str = Field(..., min_length=2, max_length=200)
    manual_inspection_required_for_damage: bool
    shipping_charge_refundable_on_merchant_fault: bool
    shipping_charge_refundable_on_customer_preference: bool
    notes: str | None = None


# --- Cases ---

class CaseCreateRequest(BaseModel):
    message_text: str = Field(..., min_length=2, max_length=4000)
    channel: str = Field(default="whatsapp", max_length=32)
    extraction: ComplaintExtraction
    order_id: str | None = None
    customer_id: str | None = None
    priority: PriorityLiteral = "NORMAL"
    assigned_to: str | None = None


class MatchOrderRequest(BaseModel):
    order_id: str
    confirm: bool = True
    reason: str = Field(default="Staff verified customer order match.", max_length=300)


class ProposeResolutionRequest(BaseModel):
    proposed_action: str | None = Field(default=None, max_length=120)
    custom_note: str | None = Field(default=None, max_length=500)


class ApproveResolutionRequest(BaseModel):
    decision: Literal["APPROVED", "EDITED_AND_APPROVED", "REQUEST_INFO", "REJECTED"]
    approved_action: str = Field(..., min_length=2, max_length=120)
    approved_response: str = Field(..., min_length=2, max_length=2000)
    reason: str = Field(..., min_length=2, max_length=500)


class RequestInfoRequest(BaseModel):
    missing_fields: list[str] = Field(..., min_length=1)
    message_draft: str = Field(..., min_length=2, max_length=2000)
    reason: str = Field(default="Requested missing details from customer.", max_length=300)


class StatusTransitionRequest(BaseModel):
    new_status: CaseStatusLiteral
    reason: str = Field(..., min_length=2, max_length=500)
    assigned_to: str | None = None


class CostCreateRequest(BaseModel):
    cost_type: CostTypeLiteral
    amount: Decimal = Field(..., ge=0, max_digits=12, decimal_places=2)
    currency: str = Field(default="PKR", min_length=3, max_length=3)
    note: str | None = Field(default=None, max_length=300)

    @field_validator("currency")
    @classmethod
    def uppercase_currency(cls, v: str) -> str:
        return v.upper()


class CaseMessageOut(BaseModel):
    id: str
    direction: str
    channel: str
    message_text: str
    language: str
    created_at: datetime


class CaseEventOut(BaseModel):
    id: str
    actor_id: str | None
    actor_name: str | None
    event_type: str
    old_value: str | None
    new_value: str | None
    reason: str | None
    created_at: datetime


class CaseResolutionOut(BaseModel):
    id: str
    proposed_action: str
    approved_action: str | None
    decision: str
    draft_response: str
    approved_response: str | None
    policy_version: int | None
    proposed_by_name: str | None
    approved_by_name: str | None
    approved_at: datetime | None
    created_at: datetime


class CaseCostOut(BaseModel):
    id: str
    cost_type: str
    amount: Decimal
    currency: str
    note: str | None
    recorded_by_name: str
    created_at: datetime


class CostSummaryOut(BaseModel):
    operational_case_cost: Decimal
    forward_shipping: Decimal | None
    reverse_shipping: Decimal | None
    repackaging_handling: Decimal | None
    damage_write_off: Decimal | None
    cod_fee: Decimal | None
    other_cost: Decimal | None
    refund_amount: Decimal | None
    replacement_cost: Decimal | None
    currency: str = "PKR"
    formula: str = "Recorded operational case cost = reverse_shipping + repackaging_handling + damage_write_off + other_cost"
    has_recorded_operational_costs: bool


class EvidenceFileOut(BaseModel):
    id: str
    original_filename: str
    media_type: str
    non_authoritative_notes: str | None
    uploaded_by_name: str
    created_at: datetime
    download_url: str


class CaseListItemOut(BaseModel):
    id: str
    case_reference: str
    customer_name: str | None
    masked_phone: str | None
    category: str
    summary: str
    status: str
    priority: str
    order_id: str | None
    order_number: str | None
    assignee_name: str | None
    eligibility: str | None
    operational_cost: Decimal | None
    created_at: datetime
    closed_at: datetime | None


class CaseDetailOut(BaseModel):
    id: str
    shop_id: str
    case_reference: str
    category: str
    summary: str
    status: str
    priority: str
    assigned_to: str | None
    assignee_name: str | None
    extracted_json: dict | None
    policy_result_json: dict | None
    allowed_next_statuses: list[str]
    created_at: datetime
    closed_at: datetime | None
    customer_id: str | None
    customer_name: str | None
    masked_phone: str | None
    order: OrderDetailOut | None
    messages: list[CaseMessageOut]
    events: list[CaseEventOut]
    resolutions: list[CaseResolutionOut]
    costs: list[CaseCostOut]
    cost_summary: CostSummaryOut
    evidence_files: list[EvidenceFileOut]
    duplicate_warning: str | None = None


# --- Analytics ---

class CategoryStat(BaseModel):
    category: str
    count: int
    operational_cost: Decimal


class ProductVariantStat(BaseModel):
    product_name: str
    size: str
    colour: str
    sku: str
    case_count: int


class ChannelStat(BaseModel):
    channel: str
    count: int


class CourierStat(BaseModel):
    courier: str
    count: int


class OutcomeStat(BaseModel):
    status: str
    count: int


class AnalyticsSummaryOut(BaseModel):
    date_range_label: str
    start_date: str | None
    end_date: str | None
    is_synthetic_demo: bool = True
    disclaimer: str = "Operational estimates from recorded synthetic demo data; refund and replacement values are shown separately from operational case costs."
    open_cases: int
    awaiting_approval_cases: int
    awaiting_info_cases: int
    resolved_cases_in_range: int
    total_cases_in_range: int
    delivered_orders_in_cohort: int
    orders_with_return_request: int
    return_request_rate_pct: Decimal
    return_rate_formula: str = "Return-request rate = (orders with >=1 return/exchange case / delivered orders in same cohort) x 100"
    avg_resolution_hours: Decimal | None
    manual_review_percentage: Decimal
    total_operational_cost: Decimal
    total_refund_amount: Decimal
    total_replacement_cost: Decimal
    cost_formula: str = "Recorded operational case cost = reverse_shipping + repackaging_handling + damage_write_off + other_cost"
    cases_by_category: list[CategoryStat]
    recent_cases: list[CaseListItemOut]


class AnalyticsReturnsOut(BaseModel):
    date_range_label: str
    is_synthetic_demo: bool = True
    cases_by_category: list[CategoryStat]
    by_product_variant: list[ProductVariantStat]
    by_channel: list[ChannelStat]
    by_courier: list[CourierStat]
    outcome_distribution: list[OutcomeStat]
    repeat_complaint_customers: list[dict]
