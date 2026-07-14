import os
import uuid

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import settings
from app.models.item import Product, ProductVariant, Review
from app.models.user import User
from app.schemas.item import (
    ProductCreate,
    ProductUpdate,
    ProductStatusUpdate,
    PaginatedProducts,
    VariantCreate,
    VariantUpdate,
    ReviewCreate,
)


def list_products(
    db: Session,
    *,
    page: int = 1,
    limit: int = 20,
    category: str | None = None,
    keyword: str | None = None,
    sort: str | None = None,
) -> PaginatedProducts:
    query = db.query(Product)

    if category:
        query = query.filter(Product.category_id == category)
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(or_(Product.name.ilike(like), Product.description.ilike(like)))

    if sort == "price_asc":
        query = query.order_by(Product.base_price.asc())
    elif sort == "price_desc":
        query = query.order_by(Product.base_price.desc())
    else:
        query = query.order_by(Product.created_at.desc())

    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()
    return PaginatedProducts(items=items, page=page, limit=limit, total=total)


def get_product(db: Session, product_id: str) -> Product:
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    return product


def create_product(db: Session, payload: ProductCreate) -> Product:
    product = Product(
        name=payload.name,
        description=payload.description,
        category_id=payload.categoryId,
        sku=payload.sku,
        base_price=payload.price,
        stock=payload.stock,
        weight=payload.weight,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def update_product(db: Session, product_id: str, payload: ProductUpdate) -> Product:
    product = get_product(db, product_id)

    data = payload.model_dump(exclude_unset=True)
    if "categoryId" in data:
        product.category_id = data.pop("categoryId")
    if "price" in data:
        product.base_price = data.pop("price")
    for field, value in data.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)
    return product


def delete_product(db: Session, product_id: str) -> None:
    product = get_product(db, product_id)
    db.delete(product)
    db.commit()


def update_product_status(
    db: Session, product_id: str, payload: ProductStatusUpdate
) -> Product:
    product = get_product(db, product_id)
    product.status = payload.status
    db.commit()
    db.refresh(product)
    return product


def list_variants(db: Session, product_id: str) -> list[ProductVariant]:
    return get_product(db, product_id).variants


def create_variant(db: Session, product_id: str, payload: VariantCreate) -> ProductVariant:
    get_product(db, product_id)
    variant = ProductVariant(product_id=product_id, **payload.model_dump())
    db.add(variant)
    db.commit()
    db.refresh(variant)
    return variant


def update_variant(
    db: Session, product_id: str, variant_id: str, payload: VariantUpdate
) -> ProductVariant:
    variant = (
        db.query(ProductVariant)
        .filter(ProductVariant.id == variant_id, ProductVariant.product_id == product_id)
        .first()
    )
    if not variant:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Variant not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(variant, field, value)
    db.commit()
    db.refresh(variant)
    return variant


def delete_variant(db: Session, product_id: str, variant_id: str) -> None:
    variant = (
        db.query(ProductVariant)
        .filter(ProductVariant.id == variant_id, ProductVariant.product_id == product_id)
        .first()
    )
    if not variant:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Variant not found")
    db.delete(variant)
    db.commit()


def list_reviews(db: Session, product_id: str) -> list[Review]:
    return get_product(db, product_id).reviews


def create_review(
    db: Session, product_id: str, user: User, payload: ReviewCreate
) -> Review:
    get_product(db, product_id)
    review = Review(product_id=product_id, user_id=user.id, **payload.model_dump())
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


def save_upload(filename: str | None, contents: bytes) -> dict:
    ext = os.path.splitext(filename or "")[1] or ".bin"
    stored_name = f"{uuid.uuid4()}{ext}"
    dest_path = os.path.join(settings.upload_dir, stored_name)

    with open(dest_path, "wb") as f:
        f.write(contents)

    return {"image_url": f"/static/uploads/{stored_name}"}
