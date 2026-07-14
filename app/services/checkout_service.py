import random
from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User, UserAddress
from app.models.cart import Cart
from app.models.order import Order, OrderItem, OrderStatus
from app.models.payment import Payment, PaymentStatus
from app.models.shipping import ShippingMethod, Shipment
from app.schemas.order import (
    CheckoutAddressRequest,
    CheckoutShippingRequest,
    CheckoutPaymentRequest,
)

# In-memory scratch space between checkout steps (cleared on server reload).
_checkout_sessions: dict[str, dict] = {}


def save_shipping_address(
    db: Session, user: User, payload: CheckoutAddressRequest
) -> dict:
    address = UserAddress(
        user_id=user.id,
        recipient_name=payload.recipient,
        phone=payload.phone,
        address_line1=payload.address,
        address_line2=payload.address_line2,
        city=payload.city,
        state=payload.state,
        postal_code=payload.postal_code,
        country=payload.country,
    )
    db.add(address)

    if payload.phone:
        user.phone = payload.phone

    db.commit()
    db.refresh(address)

    session = _checkout_sessions.setdefault(str(user.id), {})
    session["address_id"] = address.id
    return {"address_id": address.id}


def select_shipping_method(
    db: Session, user: User, payload: CheckoutShippingRequest
) -> dict:
    method = (
        db.query(ShippingMethod)
        .filter(ShippingMethod.name.ilike(payload.shippingMethod.value))
        .first()
    )
    if not method:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            f"Shipping method '{payload.shippingMethod.value}' is not available",
        )

    session = _checkout_sessions.setdefault(str(user.id), {})
    session["shipping_method_id"] = method.id
    return {
        "shipping_method": method.name,
        "shipping_method_id": method.id,
        "price": method.price,
        "estimated_days": method.estimated_days,
    }


def submit_payment_details(user: User, payload: CheckoutPaymentRequest) -> dict:
    session = _checkout_sessions.setdefault(str(user.id), {})
    session["payment_method"] = payload.paymentMethod
    session["payment_token"] = payload.paymentToken
    return {"status": "payment_details_received"}


def confirm_order(db: Session, user: User) -> Order:
    session = _checkout_sessions.setdefault(str(user.id), {})

    address_id = session.get("address_id")
    if not address_id:
        latest_address = (
            db.query(UserAddress)
            .filter(UserAddress.user_id == user.id)
            .order_by(UserAddress.created_at.desc())
            .first()
        )
        if not latest_address:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "No shipping address found. Call POST /checkout/address first.",
            )
        address_id = latest_address.id
        session["address_id"] = address_id

    shipping_method_id = session.get("shipping_method_id")
    if shipping_method_id:
        shipping_method = db.get(ShippingMethod, shipping_method_id)
    else:
        shipping_method = (
            db.query(ShippingMethod)
            .filter(ShippingMethod.name.ilike("standard"))
            .first()
        )
        if not shipping_method:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "No shipping method found. Call POST /checkout/shipping first.",
            )
        session["shipping_method_id"] = shipping_method.id

    payment_method = session.get("payment_method")
    if not payment_method:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Payment details are required. Call POST /checkout/payment first.",
        )

    cart = db.query(Cart).filter(Cart.user_id == user.id).first()
    if not cart or not cart.items:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cart is empty")

    subtotal = sum(item.subtotal for item in cart.items)
    shipping_fee = shipping_method.price if shipping_method else 0
    tax = round(float(subtotal) * 0.10, 2)
    total = float(subtotal) + float(shipping_fee) + tax

    payment = Payment(
        payment_method=payment_method,
        amount=total,
        status=PaymentStatus.SUCCESS,
        transaction_id=f"txn_{random.randint(100000, 999999)}",
        paid_at=datetime.utcnow(),
    )
    db.add(payment)
    db.flush()

    order = Order(
        user_id=user.id,
        address_id=address_id,
        payment_id=payment.id,
        order_number=f"ORD-{random.randint(100000, 999999)}",
        subtotal=subtotal,
        discount=0,
        shipping_fee=shipping_fee,
        tax=tax,
        total=total,
        status=OrderStatus.PAID,
    )
    db.add(order)
    db.flush()

    for cart_item in cart.items:
        db.add(
            OrderItem(
                order_id=order.id,
                variant_id=cart_item.variant_id,
                quantity=cart_item.quantity,
                unit_price=cart_item.price,
                subtotal=cart_item.subtotal,
            )
        )

    if shipping_method:
        db.add(Shipment(order_id=order.id, shipping_method_id=shipping_method.id))

    for cart_item in list(cart.items):
        db.delete(cart_item)

    db.commit()
    db.refresh(order)

    _checkout_sessions.pop(str(user.id), None)
    return order
