from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import engine, SessionLocal, Base
from app import models  # noqa: F401  (registers all tables on Base.metadata)
from app.models.user import Role
from app.security import hash_password
from app.models.user import User, UserStatus
from app.models.shipping import ShippingMethod
from app.exception_handlers import register_exception_handlers

from app.routes import auth, users, categories, items, cart, checkout, orders, admin

app = FastAPI(
    title="E-Commerce Shopify REST API",
    description="Storefront(Customer Side) + Admin Side API based on shopify flowchart & schema.",
    version="1.0.0",
)
register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

# --- Routers -----------------------------------------------------------
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(categories.router)
app.include_router(items.router)          # /products, variants, reviews
app.include_router(items.upload_router)   # /upload
app.include_router(cart.router)
app.include_router(checkout.router)
app.include_router(orders.router)
app.include_router(admin.router)          # /admin/*


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)
    _seed_roles_and_admin()
    _seed_shipping_methods()


def _seed_roles_and_admin() -> None:
    """Ensure Admin/Customer roles exist, and a default admin login is available."""
    db = SessionLocal()
    try:
        admin_role = db.query(Role).filter(Role.name == "Admin").first()
        if not admin_role:
            admin_role = Role(name="Admin", description="Full backend access")
            db.add(admin_role)

        customer_role = db.query(Role).filter(Role.name == "Customer").first()
        if not customer_role:
            customer_role = Role(name="Customer", description="Storefront customer")
            db.add(customer_role)

        db.commit()
        db.refresh(admin_role)

        admin_user = db.query(User).filter(User.email == "admin@shopfront.dev").first()
        if not admin_user:
            admin_user = User(
                role_id=admin_role.id,
                first_name="Store",
                last_name="Admin",
                email="admin@shopfront.dev",
                password_hash=hash_password("ChangeMe123!"),
                status=UserStatus.ACTIVE,
                email_verified=True,
            )
            db.add(admin_user)
            db.commit()
    finally:
        db.close()


def _seed_shipping_methods() -> None:
    """Ensure Standard / Express shipping options exist for checkout."""
    defaults = [
        {"name": "standard", "price": 9.99, "estimated_days": 5},
        {"name": "express", "price": 19.99, "estimated_days": 2},
    ]
    db = SessionLocal()
    try:
        for item in defaults:
            exists = (
                db.query(ShippingMethod)
                .filter(ShippingMethod.name.ilike(item["name"]))
                .first()
            )
            if not exists:
                db.add(ShippingMethod(**item))
        db.commit()
    finally:
        db.close()



@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "service": "ecommerce-api"}
