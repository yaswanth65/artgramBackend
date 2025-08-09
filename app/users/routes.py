# app/users/routes.py

from fastapi import APIRouter, HTTPException, Depends
from app.database import fetch_all, fetch_one, execute_query
from app.utils.role_checker import role_required
from datetime import datetime

router = APIRouter(prefix="/api/users", tags=["Users"])

# ========================
# LIST ALL USERS (Admin only)
# ========================
@router.get("/")
def list_users(user=Depends(role_required("admin"))):
    users = fetch_all("SELECT user_id, name, email, phone, role, franchise_id, is_deleted FROM users")
    return {"users": users}

# ========================
# CREATE NEW USER (Admin)
# ========================
@router.post("/")
def create_user(
    name: str, email: str, phone: str, password: str, role: str, franchise_id: int = None,
    user=Depends(role_required("admin"))
):
    if role not in ["manager", "customer"]:
        raise HTTPException(status_code=400, detail="Invalid role for creation")

    existing = fetch_one("SELECT * FROM users WHERE email = %s", (email,))
    if existing:
        raise HTTPException(status_code=400, detail="Email already exists")

    execute_query("""
        INSERT INTO users (name, email, phone, password_hash, role, franchise_id, created_at, created_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (name, email, phone, password, role, franchise_id, datetime.now(), user["name"]))

    return {"message": f"{role.capitalize()} created successfully"}

# ========================
# UPDATE USER (Admin)
# ========================
@router.put("/{user_id}")
def update_user(user_id: int, name: str = None, phone: str = None, role: str = None, franchise_id: int = None,
                user=Depends(role_required("admin"))):
    existing = fetch_one("SELECT * FROM users WHERE user_id = %s", (user_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="User not found")

    # Build dynamic query
    updates = []
    params = []
    if name:
        updates.append("name = %s")
        params.append(name)
    if phone:
        updates.append("phone = %s")
        params.append(phone)
    if role:
        updates.append("role = %s")
        params.append(role)
    if franchise_id is not None:
        updates.append("franchise_id = %s")
        params.append(franchise_id)

    if not updates:
        raise HTTPException(status_code=400, detail="No update data provided")

    params.append(user_id)
    query = f"UPDATE users SET {', '.join(updates)}, updated_at = %s, updated_by = %s WHERE user_id = %s"
    params.insert(-1, datetime.now())
    params.insert(-1, user["name"])

    execute_query(query, tuple(params))
    return {"message": "User updated successfully"}

# ========================
# SOFT DELETE USER (Admin)
# ========================
@router.delete("/{user_id}")
def delete_user(user_id: int, user=Depends(role_required("admin"))):
    existing = fetch_one("SELECT * FROM users WHERE user_id = %s", (user_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="User not found")

    execute_query("""
        UPDATE users SET is_deleted = 1, updated_at = %s, updated_by = %s WHERE user_id = %s
    """, (datetime.now(), user["name"], user_id))

    return {"message": "User deleted successfully"}
