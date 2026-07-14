"""
Import every model module here so that SQLAlchemy's declarative mapper
can resolve string-based relationship() references between them, and so
Base.metadata.create_all() picks up every table.
"""
from app.models.user import Role, User, UserAddress, RefreshToken  # noqa: F401
from app.models.category import Category  # noqa: F401
from app.models.item import Product, ProductImage, ProductVariant, Review  # noqa: F401
from app.models.cart import Cart, CartItem  # noqa: F401
from app.models.payment import Payment  # noqa: F401
from app.models.shipping import ShippingMethod, Shipment  # noqa: F401
from app.models.promotion import Coupon, CouponUsage  # noqa: F401
from app.models.order import Order, OrderItem  # noqa: F401
from app.models.setting import Setting  # noqa: F401
