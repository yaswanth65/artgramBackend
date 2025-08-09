from fastapi import APIRouter, HTTPException, Depends
from app.database import fetch_all, fetch_one, execute_query
from app.utils.role_checker import role_required
from datetime import datetime

router = APIRouter(prefix="/api/franchises", tags=["Franchises"])

# List all franchises
@router.get("/")
def list_franchises(user=Depends(role_required("admin"))):
    franchises = fetch_all("""
        SELECT franchise_id, name, address, city, state, pincode, phone, email, is_deleted
        FROM franchises WHERE is_deleted = 0
    """)
    return {"franchises": franchises}

# Create new franchise
@router.post("/")
def create_franchise(
    name: str,
    address: str,
    city: str,
    state: str,
    pincode: str,
    phone: str,
    email: str,
    user=Depends(role_required("admin"))
):
    existing = fetch_one("SELECT franchise_id FROM franchises WHERE name = %s AND is_deleted = 0", (name,))
    if existing:
        raise HTTPException(status_code=400, detail="Franchise already exists")

    execute_query("""
        INSERT INTO franchises (name, address, city, state, pincode, phone, email, created_at, created_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (name, address, city, state, pincode, phone, email, datetime.now(), user["name"]))

    return {"message": "Franchise created successfully"}

# Update franchise (partial update)
@router.put("/{franchise_id}")
def update_franchise(
    franchise_id: int,
    name: str = None,
    address: str = None,
    city: str = None,
    state: str = None,
    pincode: str = None,
    phone: str = None,
    email: str = None,
    user=Depends(role_required("admin"))
):
    existing = fetch_one("SELECT * FROM franchises WHERE franchise_id = %s AND is_deleted = 0", (franchise_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Franchise not found")

    updates = []
    params = []
    if name:
        updates.append("name = %s")
        params.append(name)
    if address:
        updates.append("address = %s")
        params.append(address)
    if city:
        updates.append("city = %s")
        params.append(city)
    if state:
        updates.append("state = %s")
        params.append(state)
    if pincode:
        updates.append("pincode = %s")
        params.append(pincode)
    if phone:
        updates.append("phone = %s")
        params.append(phone)
    if email:
        updates.append("email = %s")
        params.append(email)

    if not updates:
        raise HTTPException(status_code=400, detail="No update data provided")

    params.append(datetime.now())
    params.append(user["name"])
    params.append(franchise_id)

    query = f"""
        UPDATE franchises
        SET {', '.join(updates)}, updated_at = %s, updated_by = %s
        WHERE franchise_id = %s
    """

    execute_query(query, tuple(params))
    return {"message": "Franchise updated successfully"}

# Soft delete franchise
@router.delete("/{franchise_id}")
def delete_franchise(franchise_id: int, user=Depends(role_required("admin"))):
    existing = fetch_one("SELECT * FROM franchises WHERE franchise_id = %s AND is_deleted = 0", (franchise_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Franchise not found")

    execute_query("""
        UPDATE franchises SET is_deleted = 1, updated_at = %s, updated_by = %s WHERE franchise_id = %s
    """, (datetime.now(), user["name"], franchise_id))

    return {"message": "Franchise deleted successfully"}
