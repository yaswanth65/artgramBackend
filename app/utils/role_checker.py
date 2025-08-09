# app/utils/role_checker.py

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer
from app.utils.jwt_handler import decode_access_token

security = HTTPBearer()

def get_current_user(token: str = Depends(security)):
    """
    Extracts user details from JWT token.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials"
    )

    payload = decode_access_token(token.credentials)
    if not payload or "user_id" not in payload or "role" not in payload:
        raise credentials_exception

    return payload  # { "user_id": 1, "role": "admin" }

def role_required(*allowed_roles):
    """
    Dependency for role-based authorization.
    Usage: Depends(role_required("admin", "manager"))
    """
    def wrapper(user: dict = Depends(get_current_user)):
        if user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action"
            )
        return user
    return wrapper

