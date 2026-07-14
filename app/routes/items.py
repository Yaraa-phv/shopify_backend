from fastapi import APIRouter, Depends, Query, UploadFile, File, status
from sqlalchemy.orm import Session

from app.deps import get_db, get_current_admin, get_current_user
from app.models.user import User
from app.schemas.item import (
    ProductCreate,
    ProductUpdate,
    ProductStatusUpdate,
    ProductOut,
    ProductDetailOut,
    PaginatedProducts,
    ProductSort,
    VariantCreate,
    VariantUpdate,
    VariantOut,
    ReviewCreate,
    ReviewOut,
)
from app.services import product_service

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("", response_model=PaginatedProducts)
def list_products(
    page: int = Query(1, ge=1, description="Page number (starts at 1)"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    category: str | None = Query(None, description="Filter by category ID"),
    keyword: str | None = Query(None, description="Search in product name / description"),
    sort: ProductSort | None = Query(
        None,
        description="Sort order. Select one: newest, price_asc, or price_desc.",
    ),
    db: Session = Depends(get_db),
):
    """Public: browse the product catalog with filtering, search & sort."""
    return product_service.list_products(
        db,
        page=page,
        limit=limit,
        category=category,
        keyword=keyword,
        sort=sort.value if sort else None,
    )


@router.get("/{product_id}", response_model=ProductDetailOut)
def get_product(product_id: str, db: Session = Depends(get_db)):
    """Public: product detail page, including images & variants."""
    return product_service.get_product(db, product_id)


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    return product_service.create_product(db, payload)


@router.put("/{product_id}", response_model=ProductOut)
def update_product(
    product_id: str,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    return product_service.update_product(db, product_id, payload)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: str,
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    product_service.delete_product(db, product_id)
    return None


@router.patch("/{product_id}/status", response_model=ProductOut)
def update_product_status(
    product_id: str,
    payload: ProductStatusUpdate,
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    """Toggle a product between ACTIVE / DRAFT / DISABLED."""
    return product_service.update_product_status(db, product_id, payload)


@router.get("/{product_id}/variants", response_model=list[VariantOut])
def list_variants(product_id: str, db: Session = Depends(get_db)):
    return product_service.list_variants(db, product_id)


@router.post(
    "/{product_id}/variants", response_model=VariantOut, status_code=status.HTTP_201_CREATED
)
def create_variant(
    product_id: str,
    payload: VariantCreate,
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    return product_service.create_variant(db, product_id, payload)


@router.put("/{product_id}/variants/{variant_id}", response_model=VariantOut)
def update_variant(
    product_id: str,
    variant_id: str,
    payload: VariantUpdate,
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    return product_service.update_variant(db, product_id, variant_id, payload)


@router.delete("/{product_id}/variants/{variant_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_variant(
    product_id: str,
    variant_id: str,
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    product_service.delete_variant(db, product_id, variant_id)
    return None


@router.get("/{product_id}/reviews", response_model=list[ReviewOut])
def list_reviews(product_id: str, db: Session = Depends(get_db)):
    """Public: read product reviews."""
    return product_service.list_reviews(db, product_id)


@router.post(
    "/{product_id}/reviews", response_model=ReviewOut, status_code=status.HTTP_201_CREATED
)
def create_review(
    product_id: str,
    payload: ReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Customer: leave a review for a product."""
    return product_service.create_review(db, product_id, current_user, payload)


upload_router = APIRouter(tags=["Upload"])


@upload_router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_image(
    file: UploadFile = File(...),
    _admin=Depends(get_current_admin),
):
    """Admin: upload a product image, returning a URL to attach to a product."""
    contents = await file.read()
    return product_service.save_upload(file.filename, contents)
