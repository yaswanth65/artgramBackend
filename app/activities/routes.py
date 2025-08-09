from fastapi import APIRouter, HTTPException, Depends
from app.database import fetch_all, fetch_one, execute_query
from app.utils.role_checker import role_required
from datetime import datetime
import json

router = APIRouter(prefix="/api/activities", tags=["Activities"])

# List all activities (Admin and Manager)
@router.get("/")
def list_activities(user=Depends(role_required("admin", "manager"))):
    activities = fetch_all("""
        SELECT activity_id, name, description, franchise_id, price_per_person, group_pricing,
               max_capacity_per_session, is_deleted
        FROM activities
        WHERE is_deleted = 0
    """)
    # Convert group_pricing json string to dict for each activity
    for activity in activities:
        if activity.get("group_pricing"):
            try:
                activity["group_pricing"] = json.loads(activity["group_pricing"])
            except Exception:
                activity["group_pricing"] = {}
    return {"activities": activities}

# Create a new activity (Admin and Manager)
@router.post("/")
def create_activity(
    name: str,
    description: str,
    franchise_id: int = None,
    price_per_person: float = 0.0,
    group_pricing: dict = None,
    max_capacity_per_session: int = 0,
    user=Depends(role_required("admin", "manager"))
):
    existing = fetch_one("SELECT * FROM activities WHERE name = %s AND is_deleted = 0", (name,))
    if existing:
        raise HTTPException(status_code=400, detail="Activity already exists")

    group_pricing_json = json.dumps(group_pricing) if group_pricing else None

    execute_query("""
        INSERT INTO activities
        (name, description, franchise_id, price_per_person, group_pricing, max_capacity_per_session,
         created_at, created_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (name, description, franchise_id, price_per_person, group_pricing_json, max_capacity_per_session,
          datetime.now(), user["name"]))

    return {"message": "Activity created successfully"}

# Update activity (Admin and Manager)
@router.put("/{activity_id}")
def update_activity(
    activity_id: int,
    name: str = None,
    description: str = None,
    franchise_id: int = None,
    price_per_person: float = None,
    group_pricing: dict = None,
    max_capacity_per_session: int = None,
    user=Depends(role_required("admin", "manager"))
):
    existing = fetch_one("SELECT * FROM activities WHERE activity_id = %s AND is_deleted = 0", (activity_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Activity not found")

    updates = []
    params = []

    if name:
        updates.append("name = %s")
        params.append(name)
    if description:
        updates.append("description = %s")
        params.append(description)
    if franchise_id is not None:
        updates.append("franchise_id = %s")
        params.append(franchise_id)
    if price_per_person is not None:
        updates.append("price_per_person = %s")
        params.append(price_per_person)
    if group_pricing is not None:
        updates.append("group_pricing = %s")
        params.append(json.dumps(group_pricing))
    if max_capacity_per_session is not None:
        updates.append("max_capacity_per_session = %s")
        params.append(max_capacity_per_session)

    if not updates:
        raise HTTPException(status_code=400, detail="No update data provided")

    params.append(datetime.now())
    params.append(user["name"])
    params.append(activity_id)

    query = f"""
        UPDATE activities
        SET {', '.join(updates)}, updated_at = %s, updated_by = %s
        WHERE activity_id = %s
    """

    execute_query(query, tuple(params))
    return {"message": "Activity updated successfully"}

# Soft delete activity (Admin and Manager)
@router.delete("/{activity_id}")
def delete_activity(activity_id: int, user=Depends(role_required("admin", "manager"))):
    existing = fetch_one("SELECT * FROM activities WHERE activity_id = %s AND is_deleted = 0", (activity_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Activity not found")

    execute_query("""
        UPDATE activities SET is_deleted = 1, updated_at = %s, updated_by = %s WHERE activity_id = %s
    """, (datetime.now(), user["name"], activity_id))

    return {"message": "Activity deleted successfully"}
