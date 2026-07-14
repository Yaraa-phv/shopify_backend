from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User, Role, UserStatus
from app.models.cart import Cart
from app.schemas.user import RegisterRequest, LoginRequest, TokenResponse
from app.security import hash_password, verify_password, create_access_token
from app.services import user_service


def register(db: Session, payload: RegisterRequest) -> User:
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Email is already registered")

    customer_role = db.query(Role).filter(Role.name == "Customer").first()
    if not customer_role:
        customer_role = Role(name="Customer", description="Storefront customer")
        db.add(customer_role)
        db.commit()
        db.refresh(customer_role)

    first_name, _, last_name = payload.name.partition(" ")

    user = User(
        role_id=customer_role.id,
        first_name=first_name or payload.name,
        last_name=last_name or "",
        email=payload.email,
        password_hash=hash_password(payload.password),
        status=UserStatus.ACTIVE,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    db.add(Cart(user_id=user.id))
    db.commit()

    return user


def login(db: Session, payload: LoginRequest) -> TokenResponse:
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    if user.status != UserStatus.ACTIVE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account is not active")

    return TokenResponse(access_token=create_access_token(subject=str(user.id)))


def get_me(db: Session, user: User) -> User:
    return user_service.sync_phone_from_addresses(db, user)
