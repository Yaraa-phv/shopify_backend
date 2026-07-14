from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.order import (
    CheckoutAddressRequest,
    CheckoutShippingRequest,
    CheckoutPaymentRequest,
    OrderDetailOut,
)
from app.services import checkout_service

router = APIRouter(prefix="/checkout", tags=["Checkout"])


@router.post("/address", status_code=status.HTTP_200_OK)
def step1_save_shipping_address(
    payload: CheckoutAddressRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Checkout step 1: save/select the shipping address."""
    return checkout_service.save_shipping_address(db, current_user, payload)


@router.post("/shipping", status_code=status.HTTP_200_OK)
def step2_select_shipping_method(
    payload: CheckoutShippingRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Checkout step 2: choose a shipping method by type (`standard` / `express`)."""
    return checkout_service.select_shipping_method(db, current_user, payload)


@router.post("/payment", status_code=status.HTTP_200_OK)
def step3_submit_payment_details(
    payload: CheckoutPaymentRequest,
    current_user: User = Depends(get_current_user),
):
    """Checkout step 3: submit payment method/token (charged on /confirm)."""
    return checkout_service.submit_payment_details(current_user, payload)


@router.post("/confirm", response_model=OrderDetailOut, status_code=status.HTTP_201_CREATED)
def step4_confirm_order(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Checkout step 4: create the final order from the cart + checkout session."""
    return checkout_service.confirm_order(db, current_user)
