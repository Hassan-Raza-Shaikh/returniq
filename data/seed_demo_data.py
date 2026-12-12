"""Idempotent synthetic demo dataset seeder for ReturnIQ.

All names, phone numbers, orders, and cases are 100% fictional/synthetic
for hackathon demonstration and testing.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy.orm import Session

from app.db.session import Base, SessionLocal, engine
from app.models.entities import (
    Case,
    CaseCost,
    CaseEvent,
    CaseMessage,
    CaseResolution,
    Customer,
    FulfilmentEvent,
    Order,
    OrderItem,
    Product,
    ProductVariant,
    ReturnPolicy,
    Shop,
    User,
)
from app.services.auth_service import hash_password


DEFAULT_POLICY_JSON = {
    "return_window_days": 7,
    "exchange_window_days": 7,
    "sale_clearance_eligible": False,
    "damaged_item_requires_evidence": True,
    "wrong_item_requires_fulfilment_verification": True,
    "used_or_opened_item_eligible": False,
    "cod_refund_method": "Bank transfer / JazzCash / Easypaisa IBAN verification required",
    "manual_inspection_required_for_damage": True,
    "shipping_charge_refundable_on_merchant_fault": True,
    "shipping_charge_refundable_on_customer_preference": False,
    "notes": "Synthetic demo policy for Zayra Apparel & Footwear: 7-day return/exchange window from delivery date; clearance items non-returnable; damaged items require photo evidence and inspection.",
}


def seed_database(db: Session | None = None, reset: bool = False) -> None:
    """Populate database with synthetic demo data if not already seeded."""
    owns_session = db is None
    if reset:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    if owns_session:
        db = SessionLocal()

    assert db is not None
    try:
        if db.query(Shop).first() and not reset:
            return

        now = datetime.now(timezone.utc)

        # --- Shops (2 tenants to demonstrate strict tenant isolation) ---
        shop1 = Shop(id="shop-zayra-001", name="Zayra Apparel & Footwear (Demo)", timezone="Asia/Karachi")
        shop2 = Shop(id="shop-khaas-002", name="Khaas Studio (Tenant 2)", timezone="Asia/Karachi")
        db.add_all([shop1, shop2])
        db.flush()

        # --- Users ---
        admin1 = User(
            id="user-ayesha-admin",
            shop_id=shop1.id,
            name="Ayesha Khan (Owner/Admin)",
            email="ayesha@zayra.pk",
            password_hash=hash_password("Admin@123"),
            role="admin",
        )
        staff1 = User(
            id="user-bilal-staff",
            shop_id=shop1.id,
            name="Bilal Ahmed (Support Staff)",
            email="bilal@zayra.pk",
            password_hash=hash_password("Staff@123"),
            role="staff",
        )
        staff1_b = User(
            id="user-sana-staff",
            shop_id=shop1.id,
            name="Sana Tariq (Warehouse & Support)",
            email="sana@zayra.pk",
            password_hash=hash_password("Staff@123"),
            role="staff",
        )
        admin2 = User(
            id="user-omar-shop2",
            shop_id=shop2.id,
            name="Omar Farooq (Tenant 2 Admin)",
            email="omar@khaas.pk",
            password_hash=hash_password("Admin@123"),
            role="admin",
        )
        db.add_all([admin1, staff1, staff1_b, admin2])
        db.flush()

        # --- Return Policies ---
        policy1 = ReturnPolicy(
            id="pol-zayra-v1",
            shop_id=shop1.id,
            version=1,
            policy_json=DEFAULT_POLICY_JSON,
            active_from=now - timedelta(days=30),
            is_active=True,
        )
        policy2 = ReturnPolicy(
            id="pol-khaas-v1",
            shop_id=shop2.id,
            version=1,
            policy_json={**DEFAULT_POLICY_JSON, "return_window_days": 14, "exchange_window_days": 14},
            active_from=now - timedelta(days=30),
            is_active=True,
        )
        db.add_all([policy1, policy2])
        db.flush()

        # --- Customers (10 synthetic customers for Shop 1 + 2 for Shop 2) ---
        customers_data = [
            ("cust-01", "Hamza Raza", "0300-5550101", "hamza.demo@example.invalid"),
            ("cust-02", "Fatima Noor", "0321-5550102", "fatima.demo@example.invalid"),
            ("cust-03", "Usman Ali", "0333-5550103", "usman.demo@example.invalid"),
            ("cust-04", "Zainab Malik", "0345-5550104", "zainab.demo@example.invalid"),
            ("cust-05", "Saad Siddiqui", "0301-5550105", "saad.demo@example.invalid"),
            ("cust-06", "Hira Sheikh", "0312-5550106", "hira.demo@example.invalid"),
            ("cust-07", "Daniyal Qureshi", "0322-5550107", "daniyal.demo@example.invalid"),
            ("cust-08", "Maham Javed", "0334-5550108", "maham.demo@example.invalid"),
            ("cust-09", "Kamran Butt", "0302-5550109", "kamran.demo@example.invalid"),
            ("cust-10", "Nadia Hussain", "0315-5550110", "nadia.demo@example.invalid"),
        ]
        cust_map: dict[str, Customer] = {}
        for cid, name, phone, email in customers_data:
            c = Customer(id=cid, shop_id=shop1.id, name=name, phone=phone, email=email)
            db.add(c)
            cust_map[cid] = c

        cust_s2 = Customer(
            id="cust-s2-01",
            shop_id=shop2.id,
            name="Tariq Mehmood",
            phone="0300-9990001",
            email="tariq.demo@example.invalid",
        )
        db.add(cust_s2)
        db.flush()

        # --- Products & Variants (9 products for Shop 1 + 1 for Shop 2) ---
        products_spec = [
            ("prod-01", "ZAY-KRT-01", "Embroidered Cotton Kurta", "Men Apparel", [
                ("var-01-m", "ZAY-KRT-01-NVY-M", "M", "Navy", 8),
                ("var-01-l", "ZAY-KRT-01-NVY-L", "L", "Navy", 5),
                ("var-01-xl", "ZAY-KRT-01-NVY-XL", "XL", "Navy", 0),
            ]),
            ("prod-02", "ZAY-LWN-02", "Festive Lawn 3-Piece Suit", "Women Apparel", [
                ("var-02-s", "ZAY-LWN-02-MRN-S", "S", "Maroon", 6),
                ("var-02-m", "ZAY-LWN-02-MRN-M", "M", "Maroon", 10),
                ("var-02-l", "ZAY-LWN-02-MRN-L", "L", "Maroon", 4),
            ]),
            ("prod-03", "ZAY-HOD-03", "Heavyweight Fleece Hoodie", "Unisex Winter", [
                ("var-03-m", "ZAY-HOD-03-BLK-M", "M", "Black", 7),
                ("var-03-l", "ZAY-HOD-03-BLK-L", "L", "Black", 9),
            ]),
            ("prod-04", "ZAY-SNK-04", "Urban Runner Sneakers", "Footwear", [
                ("var-04-41", "ZAY-SNK-04-WHT-41", "41", "White", 4),
                ("var-04-42", "ZAY-SNK-04-WHT-42", "42", "White", 6),
                ("var-04-43", "ZAY-SNK-04-WHT-43", "43", "White", 2),
            ]),
            ("prod-05", "ZAY-KHS-05", "Handcrafted Leather Khussa", "Footwear", [
                ("var-05-38", "ZAY-KHS-05-GLD-38", "38", "Mustard", 5),
                ("var-05-39", "ZAY-KHS-05-GLD-39", "39", "Mustard", 3),
            ]),
            ("prod-06", "ZAY-ABY-06", "Nida Crepe Pleated Abaya", "Women Apparel", [
                ("var-06-m", "ZAY-ABY-06-OLI-M", "M", "Olive", 5),
                ("var-06-l", "ZAY-ABY-06-OLI-L", "L", "Olive", 6),
            ]),
            ("prod-07", "ZAY-TRS-07", "Stretch Chino Trousers", "Men Apparel", [
                ("var-07-32", "ZAY-TRS-07-BGE-32", "32", "Beige", 8),
                ("var-07-34", "ZAY-TRS-07-BGE-34", "34", "Beige", 6),
            ]),
            ("prod-08", "ZAY-POL-08", "Pique Knit Polo Shirt", "Men Apparel", [
                ("var-08-m", "ZAY-POL-08-BLU-M", "M", "Blue", 12),
                ("var-08-l", "ZAY-POL-08-BLU-L", "L", "Blue", 9),
            ]),
            ("prod-09", "ZAY-JKT-09", "Quilted Puffer Jacket", "Unisex Winter", [
                ("var-09-m", "ZAY-JKT-09-GRY-M", "M", "Grey", 3),
                ("var-09-l", "ZAY-JKT-09-GRY-L", "L", "Grey", 4),
            ]),
        ]
        var_map: dict[str, ProductVariant] = {}
        for pid, sku, name, cat, variants in products_spec:
            p = Product(id=pid, shop_id=shop1.id, sku=sku, name=name, category=cat)
            db.add(p)
            for vid, vsku, size, colour, stock in variants:
                v = ProductVariant(id=vid, product_id=pid, sku=vsku, size=size, colour=colour, stock_qty=stock)
                db.add(v)
                var_map[vid] = v

        p_s2 = Product(id="prod-s2-01", shop_id=shop2.id, sku="KHS-SHW-01", name="Pashmina Shawl", category="Accessories")
        v_s2 = ProductVariant(id="var-s2-01", product_id=p_s2.id, sku="KHS-SHW-01-BLK-STD", size="STD", colour="Black", stock_qty=5)
        db.add_all([p_s2, v_s2])
        db.flush()

        # --- Orders (20 orders for Shop 1 across statuses, channels, couriers) ---
        orders_spec = [
            # (id, order_number, cust_id, channel, pm, status, courier, placed_days_ago, delivered_days_ago, items, fulfilment_variant_id)
            ("ord-1001", "ZAY-1001", "cust-01", "WhatsApp", "COD", "DELIVERED", "TCS", 6, 4, [("var-01-l", 1, Decimal("3200.00"), 1, False)], None),  # Missing fulfilment event!
            ("ord-1002", "ZAY-1002", "cust-02", "Instagram", "COD", "DELIVERED", "Leopards", 5, 2, [("var-02-m", 1, Decimal("5400.00"), 1, False)], "var-02-m"),
            ("ord-1003", "ZAY-1003", "cust-03", "Shopify", "PREPAID", "DELIVERED", "Trax", 7, 3, [("var-03-m", 1, Decimal("4100.00"), 1, False)], "var-03-m"),
            ("ord-1004", "ZAY-1004", "cust-04", "WhatsApp", "COD", "IN_TRANSIT", "Leopards", 6, None, [("var-06-m", 1, Decimal("4800.00"), 1, False)], "var-06-m"),
            ("ord-1005", "ZAY-1005", "cust-05", "Shopify", "COD", "DELIVERED", "TCS", 5, 2, [("var-08-l", 1, Decimal("2200.00"), 1, False), ("var-07-32", 1, Decimal("2900.00"), 0, False)], "var-08-l"),
            ("ord-1006", "ZAY-1006", "cust-06", "Instagram", "COD", "RETURNED", "Trax", 9, None, [("var-05-38", 1, Decimal("3500.00"), 1, False)], "var-05-38"),
            ("ord-1007", "ZAY-1007", "cust-07", "Shopify", "PREPAID", "DELIVERED", "TCS", 21, 18, [("var-09-l", 1, Decimal("7800.00"), 1, False)], "var-09-l"),  # Out of 7-day window
            ("ord-1008", "ZAY-1008", "cust-01", "WhatsApp", "COD", "DELIVERED", "TCS", 12, 9, [("var-04-42", 1, Decimal("6200.00"), 1, False)], "var-04-42"),  # cust-01 second order (tests multiple orders per phone!)
            ("ord-1009", "ZAY-1009", "cust-08", "Instagram", "COD", "DELIVERED", "Leopards", 4, 1, [("var-02-s", 1, Decimal("5400.00"), 1, True)], "var-02-s"),  # Clearance item!
            ("ord-1010", "ZAY-1010", "cust-09", "Shopify", "COD", "DELIVERED", "TCS", 3, None, [("var-01-m", 1, Decimal("3200.00"), 1, False)], "var-01-m"),  # Delivered status but missing delivered_at timestamp!
            ("ord-1011", "ZAY-1011", "cust-10", "WhatsApp", "PREPAID", "DELIVERED", "Trax", 4, 2, [("var-03-l", 1, Decimal("4100.00"), 1, False)], "var-03-m"),  # Confirmed warehouse mismatch! Packed M instead of L
            ("ord-1012", "ZAY-1012", "cust-02", "Instagram", "COD", "DELIVERED", "TCS", 14, 11, [("var-05-39", 1, Decimal("3500.00"), 1, False)], "var-05-39"),
            ("ord-1013", "ZAY-1013", "cust-03", "Shopify", "COD", "DELIVERED", "Leopards", 10, 7, [("var-07-34", 1, Decimal("2900.00"), 1, False)], "var-07-34"),
            ("ord-1014", "ZAY-1014", "cust-04", "WhatsApp", "COD", "CANCELLED", None, 8, None, [("var-06-l", 1, Decimal("4800.00"), 0, False)], None),
            ("ord-1015", "ZAY-1015", "cust-05", "Shopify", "PREPAID", "DELIVERED", "TCS", 11, 8, [("var-04-41", 1, Decimal("6200.00"), 1, False)], "var-04-41"),
            ("ord-1016", "ZAY-1016", "cust-06", "Instagram", "COD", "DELIVERED", "Trax", 8, 5, [("var-02-l", 1, Decimal("5400.00"), 1, False)], "var-02-l"),
            ("ord-1017", "ZAY-1017", "cust-07", "WhatsApp", "COD", "IN_TRANSIT", "TCS", 2, None, [("var-08-m", 2, Decimal("2200.00"), 2, False)], "var-08-m"),
            ("ord-1018", "ZAY-1018", "cust-08", "Shopify", "PREPAID", "DELIVERED", "Leopards", 15, 12, [("var-04-43", 1, Decimal("6200.00"), 1, False)], "var-04-43"),
            ("ord-1019", "ZAY-1019", "cust-09", "Instagram", "COD", "DELIVERED", "TCS", 16, 13, [("var-09-m", 1, Decimal("7800.00"), 1, False)], "var-09-m"),
            ("ord-1020", "ZAY-1020", "cust-10", "Shopify", "PREPAID", "DELIVERED", "Trax", 9, 6, [("var-01-xl", 1, Decimal("3200.00"), 1, False)], "var-01-xl"),
        ]

        order_map: dict[str, Order] = {}
        for oid, onum, cid, chan, pm, st, cour, p_ago, d_ago, items, fulf_vid in orders_spec:
            o = Order(
                id=oid,
                shop_id=shop1.id,
                customer_id=cid,
                order_number=onum,
                channel=chan,
                payment_method=pm,
                status=st,
                courier=cour,
                placed_at=now - timedelta(days=p_ago),
                delivered_at=(now - timedelta(days=d_ago)) if d_ago is not None else None,
            )
            db.add(o)
            db.flush()
            order_map[oid] = o
            first_oi = None
            for vid, qty, price, fqty, clearance in items:
                oi = OrderItem(
                    order_id=o.id,
                    variant_id=vid,
                    quantity=qty,
                    unit_price=price,
                    fulfilled_quantity=fqty,
                    is_clearance=clearance,
                )
                db.add(oi)
                db.flush()
                if first_oi is None:
                    first_oi = oi
            if fulf_vid is not None and first_oi is not None:
                fe = FulfilmentEvent(
                    order_id=o.id,
                    order_item_id=first_oi.id,
                    event_type="PACKED_AND_DISPATCHED",
                    recorded_variant_id=fulf_vid,
                    notes="Warehouse barcode scan at dispatch.",
                    created_at=now - timedelta(days=max(0, p_ago - 1)),
                )
                db.add(fe)

        # Shop 2 order for tenant isolation test
        o_s2 = Order(
            id="ord-s2-2001",
            shop_id=shop2.id,
            customer_id=cust_s2.id,
            order_number="KHS-2001",
            channel="WhatsApp",
            payment_method="COD",
            status="DELIVERED",
            courier="TCS",
            placed_at=now - timedelta(days=5),
            delivered_at=now - timedelta(days=2),
        )
        db.add(o_s2)
        db.flush()
        db.add(OrderItem(order_id=o_s2.id, variant_id=v_s2.id, quantity=1, unit_price=Decimal("4500.00"), fulfilled_quantity=1))

        # --- Seeded Cases (7 for Shop 1 + 1 for Shop 2) ---
        c1 = Case(
            id="case-1001",
            shop_id=shop1.id,
            case_reference="RET-1001",
            customer_id="cust-01",
            order_id="ord-1001",
            category="WRONG_ITEM_OR_VARIANT",
            summary="Customer (roman urdu) received M but states L was ordered and requests exchange.",
            status="UNDER_REVIEW",
            priority="HIGH",
            assigned_to=staff1.id,
            extracted_json={
                "language": "roman_urdu",
                "summary": "Customer received medium but says large was ordered and requests exchange.",
                "issue_category": "WRONG_ITEM_OR_VARIANT",
                "sentiment": "frustrated",
                "order_reference": "ZAY-1001",
                "customer_name": None,
                "customer_phone": None,
                "mentioned_product": "Kurta",
                "ordered_variant_claim": "L",
                "received_variant_claim": "M",
                "requested_resolution": "exchange",
                "missing_information": [],
                "needs_human_review": True,
                "prompt_injection_detected": False,
            },
            policy_result_json={
                "eligibility": "NEEDS_REVIEW",
                "policy_version": 1,
                "rules_checked": [
                    {"rule": "active_policy_exists", "result": "PASS", "evidence": "Evaluated against merchant policy v1."},
                    {"rule": "exchange_window", "result": "PASS", "evidence": "Delivered 4 days ago; configured exchange window is 7 days."},
                    {"rule": "variant_mismatch", "result": "UNKNOWN", "evidence": "Fulfilment variant has not been recorded in packing/dispatch logs."},
                ],
                "reason_codes": ["FULFILMENT_DETAILS_MISSING"],
                "next_action": "REQUEST_FULFILMENT_VERIFICATION",
                "evaluated_at": now.isoformat(),
            },
            created_at=now - timedelta(hours=18),
        )
        db.add(c1)
        db.flush()
        db.add(CaseMessage(
            case_id=c1.id,
            direction="INBOUND",
            channel="whatsapp",
            message_text="Mujhe medium size mila hai jabke maine large order kiya tha (ZAY-1001). Exchange karna hai.",
            language="roman_urdu",
            created_at=now - timedelta(hours=18),
        ))
        db.add(CaseEvent(
            case_id=c1.id,
            actor_id=staff1.id,
            event_type="CASE_CREATED",
            old_value=None,
            new_value="UNDER_REVIEW",
            reason="Initial intake linked to ZAY-1001; awaiting packing verification.",
            created_at=now - timedelta(hours=18),
        ))

        c2 = Case(
            id="case-1002",
            shop_id=shop1.id,
            case_reference="RET-1002",
            customer_id="cust-02",
            order_id="ord-1002",
            category="DAMAGED_ITEM",
            summary="Customer reports torn stitching near sleeve on Festive Lawn 3-Piece Suit.",
            status="INSPECTION_REQUIRED",
            priority="HIGH",
            assigned_to=staff1_b.id,
            extracted_json={
                "language": "english",
                "summary": "Customer reports damaged stitching on lawn suit sleeve and requests replacement.",
                "issue_category": "DAMAGED_ITEM",
                "sentiment": "frustrated",
                "order_reference": "ZAY-1002",
                "mentioned_product": "Suit",
                "requested_resolution": "exchange",
                "missing_information": ["damage_photo_evidence"],
                "needs_human_review": True,
                "prompt_injection_detected": False,
            },
            created_at=now - timedelta(days=1, hours=6),
        )
        db.add(c2)
        db.flush()
        db.add(CaseMessage(
            case_id=c2.id,
            direction="INBOUND",
            channel="instagram",
            message_text="My Festive Lawn Suit ZAY-1002 arrived with torn stitching near the sleeve. Please replace it.",
            language="english",
            created_at=now - timedelta(days=1, hours=6),
        ))
        db.add(CaseEvent(case_id=c2.id, actor_id=staff1_b.id, event_type="CASE_CREATED", new_value="NEW", reason="Intake created", created_at=now - timedelta(days=1, hours=6)))
        db.add(CaseEvent(case_id=c2.id, actor_id=admin1.id, event_type="STATUS_CHANGED", old_value="AWAITING_APPROVAL", new_value="INSPECTION_REQUIRED", reason="Return pickup received; warehouse inspection pending", created_at=now - timedelta(hours=10)))
        db.add(CaseCost(case_id=c2.id, cost_type="reverse_shipping", amount=Decimal("250.00"), currency="PKR", note="Leopards reverse pickup", recorded_by=staff1_b.id))
        db.add(CaseCost(case_id=c2.id, cost_type="repackaging_handling", amount=Decimal("100.00"), currency="PKR", note="Inspection & repackaging", recorded_by=staff1_b.id))

        c3 = Case(
            id="case-1003",
            shop_id=shop1.id,
            case_reference="RET-1003",
            customer_id="cust-03",
            order_id="ord-1003",
            category="SIZE_EXCHANGE_REQUEST",
            summary="Customer requests size exchange from M to L for Heavyweight Fleece Hoodie.",
            status="RESOLVED",
            priority="NORMAL",
            assigned_to=staff1.id,
            extracted_json={
                "language": "roman_urdu",
                "summary": "Customer wants to exchange Medium hoodie for Large.",
                "issue_category": "SIZE_EXCHANGE_REQUEST",
                "sentiment": "polite",
                "order_reference": "ZAY-1003",
                "mentioned_product": "Hoodie",
                "ordered_variant_claim": "L",
                "received_variant_claim": "M",
                "requested_resolution": "exchange",
                "missing_information": [],
                "needs_human_review": True,
                "prompt_injection_detected": False,
            },
            created_at=now - timedelta(days=2, hours=4),
            closed_at=now - timedelta(hours=6),
        )
        db.add(c3)
        db.flush()
        db.add(CaseMessage(case_id=c3.id, direction="INBOUND", channel="whatsapp", message_text="Assalam o Alaikum, order ZAY-1003 hoodie M thori tight hai, please L size mein exchange kar dein.", language="roman_urdu", created_at=now - timedelta(days=2, hours=4)))
        db.add(CaseResolution(
            case_id=c3.id,
            proposed_action="PROPOSE_EXCHANGE_APPROVAL",
            approved_action="APPROVE_EXCHANGE_M_TO_L",
            decision="APPROVED",
            draft_response="Assalam-o-Alaikum Usman Ali, aapke order ZAY-1003 ki exchange request approve ho gayi hai.",
            approved_response="Assalam-o-Alaikum Usman Ali, aapke order ZAY-1003 ki exchange request approve ho gayi hai. Trax dispatch update share kar diya gaya hai.",
            policy_version=1,
            proposed_by=staff1.id,
            approved_by=admin1.id,
            approved_at=now - timedelta(days=1, hours=18),
        ))
        db.add(CaseEvent(case_id=c3.id, actor_id=admin1.id, event_type="RESOLUTION_APPROVED", old_value="AWAITING_APPROVAL", new_value="APPROVED", reason="Size L available in stock and within 7-day window", created_at=now - timedelta(days=1, hours=18)))
        db.add(CaseEvent(case_id=c3.id, actor_id=staff1.id, event_type="STATUS_CHANGED", old_value="RESOLUTION_IN_PROGRESS", new_value="RESOLVED", reason="Replacement hoodie L delivered to customer", created_at=now - timedelta(hours=6)))
        db.add(CaseCost(case_id=c3.id, cost_type="reverse_shipping", amount=Decimal("220.00"), currency="PKR", note="Trax reverse pickup", recorded_by=staff1.id))
        db.add(CaseCost(case_id=c3.id, cost_type="repackaging_handling", amount=Decimal("80.00"), currency="PKR", note="Quality check & restock", recorded_by=staff1.id))
        db.add(CaseCost(case_id=c3.id, cost_type="replacement_cost", amount=Decimal("2400.00"), currency="PKR", note="Replacement item cost basis (displayed separately)", recorded_by=staff1.id))

        c4 = Case(
            id="case-1004",
            shop_id=shop1.id,
            case_reference="RET-1004",
            customer_id="cust-04",
            order_id="ord-1004",
            category="DELIVERY_DELAY",
            summary="Customer asks why parcel ZAY-1004 has not arrived after 6 days.",
            status="AWAITING_APPROVAL",
            priority="NORMAL",
            assigned_to=staff1.id,
            created_at=now - timedelta(hours=12),
        )
        db.add(c4)
        db.flush()
        db.add(CaseMessage(case_id=c4.id, direction="INBOUND", channel="whatsapp", message_text="Mera parcel ZAY-1004 abhi tak nahi aaya, 6 din ho gaye hain. Kab milega?", language="roman_urdu", created_at=now - timedelta(hours=12)))
        db.add(CaseResolution(
            case_id=c4.id,
            proposed_action="SHARE_COURIER_TRACKING_UPDATE",
            decision="PENDING",
            draft_response="Assalam-o-Alaikum Zainab Malik, aapka order ZAY-1004 Leopards courier ke saath transit mein hai. Humari team courier se urgent follow-up kar rahi hai.",
            policy_version=1,
            proposed_by=staff1.id,
        ))
        db.add(CaseEvent(case_id=c4.id, actor_id=staff1.id, event_type="RESOLUTION_PROPOSED", old_value="UNDER_REVIEW", new_value="AWAITING_APPROVAL", reason="Courier tracking follow-up drafted for staff approval", created_at=now - timedelta(hours=11)))

        c5 = Case(
            id="case-1005",
            shop_id=shop1.id,
            case_reference="RET-1005",
            customer_id="cust-05",
            order_id="ord-1005",
            category="MISSING_ITEM",
            summary="Customer received Polo Shirt but Chino Trousers were missing from parcel ZAY-1005.",
            status="AWAITING_APPROVAL",
            priority="URGENT",
            assigned_to=staff1_b.id,
            created_at=now - timedelta(hours=8),
        )
        db.add(c5)
        db.flush()
        db.add(CaseMessage(case_id=c5.id, direction="INBOUND", channel="whatsapp", message_text="Order ZAY-1005 mein sirf polo shirt aayi hai, chino trousers missing hain!", language="roman_urdu", created_at=now - timedelta(hours=8)))
        db.add(CaseResolution(
            case_id=c5.id,
            proposed_action="DISPATCH_MISSING_ITEM_CHINO_32",
            decision="PENDING",
            draft_response="Hello Saad Siddiqui, our packing records show fulfilled quantity 0 for Stretch Chino Trousers (32/Beige) on ZAY-1005. Pending manager approval to dispatch the missing item.",
            policy_version=1,
            proposed_by=staff1_b.id,
        ))
        db.add(CaseEvent(case_id=c5.id, actor_id=staff1_b.id, event_type="CASE_CREATED", new_value="AWAITING_APPROVAL", reason="Packing record confirms fulfilled_quantity=0 on item 2", created_at=now - timedelta(hours=8)))

        c6 = Case(
            id="case-1006",
            shop_id=shop1.id,
            case_reference="RET-1006",
            customer_id="cust-06",
            order_id="ord-1006",
            category="COD_REFUSAL_OR_CANCELLATION",
            summary="COD parcel ZAY-1006 refused at doorstep due to customer unavailability.",
            status="CLOSED",
            priority="LOW",
            assigned_to=staff1.id,
            created_at=now - timedelta(days=4),
            closed_at=now - timedelta(days=2),
        )
        db.add(c6)
        db.flush()
        db.add(CaseMessage(case_id=c6.id, direction="INBOUND", channel="whatsapp", message_text="Rider aaya tha par main ghar par nahi thi, parcel wapas chala gaya ZAY-1006.", language="roman_urdu", created_at=now - timedelta(days=4)))
        db.add(CaseCost(case_id=c6.id, cost_type="reverse_shipping", amount=Decimal("280.00"), currency="PKR", note="Trax RTO charge", recorded_by=staff1.id))
        db.add(CaseCost(case_id=c6.id, cost_type="cod_fee", amount=Decimal("60.00"), currency="PKR", note="Courier COD return fee", recorded_by=staff1.id))
        db.add(CaseEvent(case_id=c6.id, actor_id=staff1.id, event_type="STATUS_CHANGED", old_value="NEW", new_value="CLOSED", reason="Logged RTO reason without assuming fraud", created_at=now - timedelta(days=2)))

        c7 = Case(
            id="case-1007",
            shop_id=shop1.id,
            case_reference="RET-1007",
            customer_id="cust-07",
            order_id="ord-1007",
            category="RETURN_REQUEST",
            summary="Customer requests return and refund for Puffer Jacket delivered 18 days ago.",
            status="REJECTED",
            priority="NORMAL",
            assigned_to=admin1.id,
            created_at=now - timedelta(days=1),
            closed_at=now - timedelta(hours=14),
        )
        db.add(c7)
        db.flush()
        db.add(CaseMessage(case_id=c7.id, direction="INBOUND", channel="shopify", message_text="I want to return my puffer jacket ZAY-1007 and get a refund.", language="english", created_at=now - timedelta(days=1)))
        db.add(CaseResolution(
            case_id=c7.id,
            proposed_action="PROPOSE_POLICY_REJECTION_WITH_EVIDENCE",
            approved_action="REJECT_OUT_OF_WINDOW",
            decision="REJECTED",
            draft_response="Hello Daniyal Qureshi, order ZAY-1007 was delivered 18 days ago, which exceeds our 7-day return policy window.",
            approved_response="Hello Daniyal Qureshi, order ZAY-1007 was delivered 18 days ago, which exceeds our 7-day return policy window.",
            policy_version=1,
            proposed_by=admin1.id,
            approved_by=admin1.id,
            approved_at=now - timedelta(hours=14),
        ))
        db.add(CaseEvent(case_id=c7.id, actor_id=admin1.id, event_type="RESOLUTION_REJECTED", old_value="AWAITING_APPROVAL", new_value="REJECTED", reason="Delivered 18 days ago; exceeds 7-day return window", created_at=now - timedelta(hours=14)))

        # Shop 2 Case for Tenant Isolation Verification
        c_s2 = Case(
            id="case-s2-2001",
            shop_id=shop2.id,
            case_reference="KHS-CASE-1",
            customer_id=cust_s2.id,
            order_id=o_s2.id,
            category="RETURN_REQUEST",
            summary="Tenant 2 private case — must never be visible to Zayra users.",
            status="NEW",
            priority="NORMAL",
            assigned_to=admin2.id,
            created_at=now - timedelta(hours=3),
        )
        db.add(c_s2)

        db.commit()
    finally:
        if owns_session:
            db.close()


if __name__ == "__main__":
    seed_database(reset=True)
    print("ReturnIQ synthetic demo dataset seeded successfully.")
