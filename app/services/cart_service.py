from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.cart import Cart, CartItem
from app.models.item import ProductVariant, Product
from app.models.promotion import Coupon
from app.models.user import User
from app.schemas.cart import CartItemAdd, CartItemUpdate, ApplyPromoRequest, ApplyPromoResponse


def get_or_create_cart(db: Session, user_id: str) -> Cart:
    cart = db.query(Cart).filter(Cart.user_id == user_id).first()
    if not cart:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.commit()
        db.refresh(cart)
    return cart


def get_cart(db: Session, user: User) -> Cart:
    return get_or_create_cart(db, user.id)


def add_item(db: Session, user: User, payload: CartItemAdd) -> Cart:
    variant = (
        db.query(ProductVariant)
        .filter(
            ProductVariant.id == payload.variantId,
            ProductVariant.product_id == payload.productId,
        )
        .first()
    )
    if not variant:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product variant not found")

    product = db.get(Product, payload.productId)
    if not product:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    unit_price = product.base_price + variant.additional_price

    cart = get_or_create_cart(db, user.id)

    existing_item = next((i for i in cart.items if i.variant_id == variant.id), None)
    if existing_item:
        existing_item.quantity += payload.quantity
        existing_item.subtotal = existing_item.quantity * existing_item.price
    else:
        db.add(
            CartItem(
                cart_id=cart.id,
                variant_id=variant.id,
                quantity=payload.quantity,
                price=unit_price,
                subtotal=unit_price * payload.quantity,
            )
        )

    db.commit()
    db.refresh(cart)
    return cart


def update_item(db: Session, user: User, item_id: str, payload: CartItemUpdate) -> Cart:
    cart = get_or_create_cart(db, user.id)
    item = db.query(CartItem).filter(CartItem.id == item_id, CartItem.cart_id == cart.id).first()
    if not item:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Cart item not found")

    item.quantity = payload.quantity
    item.subtotal = item.price * payload.quantity
    db.commit()
    db.refresh(cart)
    return cart


def remove_item(db: Session, user: User, item_id: str) -> Cart:
    cart = get_or_create_cart(db, user.id)
    item = db.query(CartItem).filter(CartItem.id == item_id, CartItem.cart_id == cart.id).first()
    if not item:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Cart item not found")

    db.delete(item)
    db.commit()
    db.refresh(cart)
    return cart


def apply_promo(db: Session, user: User, payload: ApplyPromoRequest) -> ApplyPromoResponse:
    coupon = (
        db.query(Coupon)
        .filter(Coupon.code == payload.promoCode, Coupon.active.is_(True))
        .first()
    )
    if not coupon:
        return ApplyPromoResponse(valid=False, discount=0, message="Invalid or expired promo code")

    cart = get_or_create_cart(db, user.id)
    cart_total = sum(i.subtotal for i in cart.items)

    if coupon.minimum_purchase and cart_total < coupon.minimum_purchase:
        return ApplyPromoResponse(
            valid=False,
            discount=0,
            message=f"Minimum purchase of {coupon.minimum_purchase} required",
        )

    if coupon.discount_type.value == "PERCENTAGE":
        discount = cart_total * (coupon.discount_value / 100)
        if coupon.maximum_discount:
            discount = min(discount, coupon.maximum_discount)
    else:
        discount = coupon.discount_value

    return ApplyPromoResponse(valid=True, discount=discount, message="Promo code applied")
