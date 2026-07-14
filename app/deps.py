from typing import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.security import decode_token
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise _unauthorized("Missing Bearer token. Login again and Authorize with access_token.")

    token = credentials.credentials.strip()
    # Swagger users sometimes paste "Bearer <token>" into the value field
    if token.lower().startswith("bearer "):
        token = token[7:].strip()

    payload = decode_token(token)
    if not payload:
        raise _unauthorized("Invalid or expired token. Call POST /auth/login and use the new access_token.")

    if payload.get("type") and payload.get("type") != "access":
        raise _unauthorized("Invalid token type.")

    user_id = payload.get("sub")

    if not user_id:
        raise _unauthorized("Token is missing subject (sub).")

    user = db.get(User, str(user_id))
    if user is None:
        raise _unauthorized("User for this token was not found.")

    if user.status != user.status.ACTIVE:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is not active")

    return user



def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user
