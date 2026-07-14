from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User, UserAddress
from app.schemas.user import UserUpdate, AddressCreate, AddressUpdate


def sync_phone_from_addresses(db: Session, user: User) -> User:
    """Backfill profile phone from a saved address when user.phone is empty."""
    if user.phone:
        return user
    address = next((a for a in user.addresses if a.is_default), None) or (
        user.addresses[0] if user.addresses else None
    )
    if address and address.phone:
        user.phone = address.phone
        db.commit()
        db.refresh(user)
    return user


def get_profile(db: Session, user: User) -> User:
    return sync_phone_from_addresses(db, user)


def update_profile(db: Session, user: User, payload: UserUpdate) -> User:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


def list_addresses(db: Session, user: User) -> list[UserAddress]:
    return db.query(UserAddress).filter(UserAddress.user_id == user.id).all()


def create_address(db: Session, user: User, payload: AddressCreate) -> UserAddress:
    address = UserAddress(user_id=user.id, **payload.model_dump())
    db.add(address)
    if payload.phone:
        user.phone = payload.phone
    db.commit()
    db.refresh(address)
    return address


def update_address(
    db: Session, user: User, address_id: str, payload: AddressUpdate
) -> UserAddress:
    address = (
        db.query(UserAddress)
        .filter(UserAddress.id == address_id, UserAddress.user_id == user.id)
        .first()
    )
    if not address:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Address not found")

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(address, field, value)
    if updates.get("phone"):
        user.phone = updates["phone"]
    db.commit()
    db.refresh(address)
    return address


def delete_address(db: Session, user: User, address_id: str) -> None:
    address = (
        db.query(UserAddress)
        .filter(UserAddress.id == address_id, UserAddress.user_id == user.id)
        .first()
    )
    if not address:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Address not found")
    db.delete(address)
    db.commit()
