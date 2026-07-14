from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.order import Order, OrderItem, OrderStatus
from app.models.payment import Payment, PaymentStatus
from app.models.user import User
from app.models.item import Product, ProductVariant
from app.models.setting import Setting
from app.schemas.order import OrderStatusUpdate, RefundRequest
from app.schemas.admin import (
    DashboardOut,
    RevenuePoint,
    TopProductOut,
    ConversionRateOut,
)


def get_dashboard(db: Session) -> DashboardOut:
    not_cancelled = Order.status != OrderStatus.CANCELLED

    total_revenue = (
        db.query(func.coalesce(func.sum(Order.total), 0)).filter(not_cancelled).scalar()
    )
    total_orders = db.query(func.count(Order.id)).filter(not_cancelled).scalar()
    total_customers = (
        db.query(func.count(User.id))
        .join(User.role)
        .filter(User.role.has(name="Customer"))
        .scalar()
    )
    avg_order_value = (total_revenue / total_orders) if total_orders else 0

    return DashboardOut(
        total_revenue=total_revenue,
        total_orders=total_orders,
        total_customers=total_customers,
        average_order_value=avg_order_value,
    )


def list_orders(db: Session, status_filter: OrderStatus | None = None) -> list[Order]:
    query = db.query(Order)
    if status_filter:
        query = query.filter(Order.status == status_filter)
    return query.order_by(Order.created_at.desc()).all()


def get_order(db: Session, order_id: str) -> Order:
    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    return order


def update_order_status(db: Session, order_id: str, payload: OrderStatusUpdate) -> Order:
    order = get_order(db, order_id)
    order.status = payload.status
    db.commit()
    db.refresh(order)
    return order


def refund_order(db: Session, order_id: str, payload: RefundRequest) -> Order:
    order = get_order(db, order_id)
    order.status = OrderStatus.CANCELLED
    if order.payment_id:
        payment = db.get(Payment, order.payment_id)
        if payment:
            payment.status = PaymentStatus.REFUNDED
    db.commit()
    db.refresh(order)
    return order


def list_customers(db: Session) -> list[User]:
    return db.query(User).join(User.role).filter(User.role.has(name="Customer")).all()


def get_customer(db: Session, customer_id: str) -> User:
    user = db.get(User, customer_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    return user


def get_customer_orders(db: Session, customer_id: str) -> list[Order]:
    return (
        db.query(Order)
        .filter(Order.user_id == customer_id)
        .order_by(Order.created_at.desc())
        .all()
    )


def revenue_analytics(db: Session) -> list[RevenuePoint]:
    rows = (
        db.query(func.strftime("%Y-%m", Order.created_at).label("period"), func.sum(Order.total))
        .group_by("period")
        .order_by("period")
        .all()
    )
    return [RevenuePoint(period=period, revenue=total or 0) for period, total in rows]


def top_products(db: Session, limit: int = 10) -> list[TopProductOut]:
    rows = (
        db.query(
            Product.id,
            Product.name,
            func.coalesce(func.sum(OrderItem.quantity), 0).label("units_sold"),
            func.coalesce(func.sum(OrderItem.subtotal), 0).label("revenue"),
        )
        .join(ProductVariant, ProductVariant.product_id == Product.id)
        .join(OrderItem, OrderItem.variant_id == ProductVariant.id, isouter=True)
        .group_by(Product.id)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(limit)
        .all()
    )
    return [
        TopProductOut(product_id=r.id, name=r.name, units_sold=r.units_sold, revenue=r.revenue)
        for r in rows
    ]


def conversion_rate(db: Session) -> ConversionRateOut:
    visitors = db.query(func.count(User.id)).scalar() or 0
    orders = db.query(func.count(Order.id)).scalar() or 0
    rate = (orders / visitors * 100) if visitors else 0.0
    return ConversionRateOut(visitors=visitors, orders=orders, conversion_rate=round(rate, 2))


def sales_analytics(db: Session) -> list[RevenuePoint]:
    rows = (
        db.query(func.date(Order.created_at).label("period"), func.sum(Order.total))
        .group_by("period")
        .order_by("period")
        .all()
    )
    return [RevenuePoint(period=str(period), revenue=total or 0) for period, total in rows]


def get_settings(db: Session) -> list[Setting]:
    return db.query(Setting).all()


def update_settings(db: Session, payload: dict[str, str]) -> list[Setting]:
    for key, value in payload.items():
        setting = db.get(Setting, key)
        if setting:
            setting.value = value
        else:
            db.add(Setting(key=key, value=value))
    db.commit()
    return db.query(Setting).all()
