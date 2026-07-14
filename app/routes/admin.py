from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.deps import get_db, get_current_admin
from app.models.order import OrderStatus
from app.schemas.order import OrderOut, OrderDetailOut, OrderStatusUpdate, RefundRequest
from app.schemas.user import UserOut
from app.schemas.admin import (
    DashboardOut,
    RevenuePoint,
    TopProductOut,
    ConversionRateOut,
    SettingOut,
)
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(get_current_admin)])


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(db: Session = Depends(get_db)):
    return admin_service.get_dashboard(db)


@router.get("/orders", response_model=list[OrderOut])
def list_all_orders(
    status_filter: OrderStatus | None = Query(
        None,
        alias="status",
        description=(
            "Filter by order status. Select one: Pending, Paid, Processing, "
            "Shipped, Delivered, Cancelled. Leave empty for all orders."
        ),
    ),
    db: Session = Depends(get_db),
):
    return admin_service.list_orders(db, status_filter)


@router.get("/orders/{order_id}", response_model=OrderDetailOut)
def get_order_detail(order_id: str, db: Session = Depends(get_db)):
    return admin_service.get_order(db, order_id)


@router.patch("/orders/{order_id}/status", response_model=OrderOut)
def update_order_status(order_id: str, payload: OrderStatusUpdate, db: Session = Depends(get_db)):
    return admin_service.update_order_status(db, order_id, payload)


@router.patch("/orders/{order_id}/refund", response_model=OrderOut)
def refund_order(order_id: str, payload: RefundRequest, db: Session = Depends(get_db)):
    return admin_service.refund_order(db, order_id, payload)


@router.get("/customers", response_model=list[UserOut])
def list_customers(db: Session = Depends(get_db)):
    return admin_service.list_customers(db)


@router.get("/customers/{customer_id}", response_model=UserOut)
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    return admin_service.get_customer(db, customer_id)


@router.get("/customers/{customer_id}/orders", response_model=list[OrderOut])
def get_customer_orders(customer_id: str, db: Session = Depends(get_db)):
    return admin_service.get_customer_orders(db, customer_id)


@router.get("/analytics/revenue", response_model=list[RevenuePoint])
def revenue_analytics(db: Session = Depends(get_db)):
    return admin_service.revenue_analytics(db)


@router.get("/analytics/top-products", response_model=list[TopProductOut])
def top_products(limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    return admin_service.top_products(db, limit)


@router.get("/analytics/conversion-rate", response_model=ConversionRateOut)
def conversion_rate(db: Session = Depends(get_db)):
    return admin_service.conversion_rate(db)


@router.get("/analytics/sales", response_model=list[RevenuePoint])
def sales_analytics(db: Session = Depends(get_db)):
    return admin_service.sales_analytics(db)


@router.get("/settings", response_model=list[SettingOut])
def get_settings(db: Session = Depends(get_db)):
    return admin_service.get_settings(db)


@router.put("/settings", response_model=list[SettingOut])
def update_settings(payload: dict[str, str], db: Session = Depends(get_db)):
    """Bulk-update settings, e.g. {"currency": "USD", "tax_rate": "0.10"}."""
    return admin_service.update_settings(db, payload)
