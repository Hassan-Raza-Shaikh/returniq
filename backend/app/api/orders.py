"""Tenant-scoped order search and verified order detail endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.db.session import get_db
from app.models.entities import FulfilmentEvent, Order, OrderItem, ProductVariant, User
from app.schemas.schemas import (
    FulfilmentEventOut,
    OrderDetailOut,
    OrderItemOut,
    OrderMatchResult,
)
from app.services.audit_service import mask_phone
from app.services.auth_service import get_current_user
from app.services.order_matcher import match_orders

router = APIRouter(prefix="/orders", tags=["orders"])


def serialize_order(order: Order) -> OrderDetailOut:
    items_out = []
    for item in order.items:
        v = item.variant
        p = v.product
        items_out.append(
            OrderItemOut(
                id=item.id,
                variant_id=v.id,
                product_id=p.id,
                product_name=p.name,
                product_sku=p.sku,
                variant_sku=v.sku,
                size=v.size,
                colour=v.colour,
                quantity=item.quantity,
                fulfilled_quantity=item.fulfilled_quantity,
                unit_price=item.unit_price,
                stock_qty=v.stock_qty,
                is_clearance=item.is_clearance,
            )
        )

    events_out = []
    for ev in order.fulfilment_events:
        rv = ev.recorded_variant
        events_out.append(
            FulfilmentEventOut(
                id=ev.id,
                order_item_id=ev.order_item_id,
                event_type=ev.event_type,
                recorded_variant_id=ev.recorded_variant_id,
                recorded_size=rv.size if rv else None,
                recorded_colour=rv.colour if rv else None,
                recorded_sku=rv.sku if rv else None,
                notes=ev.notes,
                created_at=ev.created_at,
            )
        )

    return OrderDetailOut(
        id=order.id,
        shop_id=order.shop_id,
        order_number=order.order_number,
        channel=order.channel,
        payment_method=order.payment_method,
        status=order.status,
        courier=order.courier,
        placed_at=order.placed_at,
        delivered_at=order.delivered_at,
        customer_id=order.customer.id,
        customer_name=order.customer.name,
        masked_phone=mask_phone(order.customer.phone),
        items=items_out,
        fulfilment_events=events_out,
    )


@router.get("", response_model=OrderMatchResult)
def search_orders(
    q: str | None = Query(default=None, description="Search by order number, phone, or customer name"),
    order_number: str | None = Query(default=None),
    phone: str | None = Query(default=None),
    customer_name: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return match_orders(
        db=db,
        shop_id=current_user.shop_id,
        order_reference=order_number,
        phone=phone,
        customer_name=customer_name,
        query=q,
    )


@router.get("/{order_id}", response_model=OrderDetailOut)
def get_order_detail(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = (
        db.query(Order)
        .options(
            joinedload(Order.customer),
            joinedload(Order.items).joinedload(OrderItem.variant).joinedload(ProductVariant.product),
            joinedload(Order.fulfilment_events).joinedload(FulfilmentEvent.recorded_variant),
        )
        .filter(Order.id == order_id, Order.shop_id == current_user.shop_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found in your shop.")
    return serialize_order(order)
