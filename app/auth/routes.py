# app/auth/routes.py

from fastapi import APIRouter, HTTPException, Depends, status
from app.database import fetch_one, execute_query
from app.utils.jwt_handler import create_access_token
from app.utils.role_checker import get_current_user
from datetime import datetime
import uuid

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

# ========================
# REGISTER (Customer by default)
# ========================
@router.post("/register")
def register(name: str, email: str, phone: str, password: str):
    existing_user = fetch_one("SELECT * FROM users WHERE email = %s", (email,))
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    execute_query("""
        INSERT INTO users (name, email, phone, password_hash, role, created_at, created_by)
        VALUES (%s, %s, %s, %s, 'customer', %s, %s)
    """, (name, email, phone, password, datetime.now(), name))

    return {"message": "User registered successfully"}

# ========================
# LOGIN
# ========================
@router.post("/login")
def login(email: str, password: str):
    user = fetch_one("SELECT * FROM users WHERE email = %s AND password_hash = %s AND is_deleted = 0", (email, password))
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token_data = {
        "user_id": user["user_id"],
        "role": user["role"],
        "name": user["name"]
    }
    token = create_access_token(token_data)

    return {"access_token": token, "token_type": "bearer", "role": user["role"]}

# ========================
# LOGOUT (JWT is stateless — client just discards token)
# ========================
@router.post("/logout")
def logout():
    return {"message": "Logout successful — please discard token on client side"}

# ========================
# FORGOT PASSWORD
# ========================
@router.post("/forgot-password")
def forgot_password(email: str):
    user = fetch_one("SELECT * FROM users WHERE email = %s", (email,))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    token = str(uuid.uuid4())
    execute_query("""
        INSERT INTO password_reset_tokens (user_id, token, created_at)
        VALUES (%s, %s, %s)
    """, (user["user_id"], token, datetime.now()))

    # In production, send token via email
    return {"message": "Password reset token generated", "reset_token": token}

# ========================
# RESET PASSWORD
# ========================
@router.post("/reset-password")
def reset_password(token: str, new_password: str):
    reset_data = fetch_one("SELECT * FROM password_reset_tokens WHERE token = %s AND used = 0", (token,))
    if not reset_data:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    execute_query("UPDATE users SET password_hash = %s WHERE user_id = %s", (new_password, reset_data["user_id"]))
    execute_query("UPDATE password_reset_tokens SET used = 1 WHERE reset_token_id = %s", (reset_data["reset_token_id"],))

    return {"message": "Password reset successful"}
