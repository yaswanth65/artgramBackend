from fastapi import APIRouter, HTTPException, Depends
from app.database import fetch_all, fetch_one, execute_query
from app.utils.role_checker import role_required
from datetime import datetime, date, time

router = APIRouter(prefix="/api/events", tags=["Events"])

# List all events (Admin and Manager)
@router.get("/")
def list_events(user=Depends(role_required("admin", "manager"))):
    events = fetch_all("""
        SELECT event_id, franchise_id, event_date, start_time, end_time, capacity, is_deleted
        FROM events
        WHERE is_deleted = 0
    """)
    return {"events": events}

# Create new event (Admin and Manager)
@router.post("/")
def create_event(
    franchise_id: int,
    event_date: date,
    start_time: time,
    end_time: time,
    capacity: int = 0,
    user=Depends(role_required("admin", "manager"))
):
    # Optional: Check if event clashes with existing events at franchise
    existing = fetch_one("""
        SELECT event_id FROM events 
        WHERE franchise_id = %s AND event_date = %s 
          AND ((start_time <= %s AND end_time > %s) OR (start_time < %s AND end_time >= %s))
          AND is_deleted = 0
    """, (franchise_id, event_date, start_time, start_time, end_time, end_time))

    if existing:
        raise HTTPException(status_code=400, detail="Event timing clashes with existing event")

    execute_query("""
        INSERT INTO events (franchise_id, event_date, start_time, end_time, capacity, created_at, created_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (franchise_id, event_date, start_time, end_time, capacity, datetime.now(), user["name"]))

    return {"message": "Event created successfully"}

# Update event (Admin and Manager)
@router.put("/{event_id}")
def update_event(
    event_id: int,
    franchise_id: int = None,
    event_date: date = None,
    start_time: time = None,
    end_time: time = None,
    capacity: int = None,
    user=Depends(role_required("admin", "manager"))
):
    existing = fetch_one("SELECT * FROM events WHERE event_id = %s AND is_deleted = 0", (event_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Event not found")

    updates = []
    params = []
    if franchise_id is not None:
        updates.append("franchise_id = %s")
        params.append(franchise_id)
    if event_date is not None:
        updates.append("event_date = %s")
        params.append(event_date)
    if start_time is not None:
        updates.append("start_time = %s")
        params.append(start_time)
    if end_time is not None:
        updates.append("end_time = %s")
        params.append(end_time)
    if capacity is not None:
        updates.append("capacity = %s")
        params.append(capacity)

    if not updates:
        raise HTTPException(status_code=400, detail="No update data provided")

    params.append(datetime.now())
    params.append(user["name"])
    params.append(event_id)

    query = f"""
        UPDATE events
        SET {', '.join(updates)}, updated_at = %s, updated_by = %s
        WHERE event_id = %s
    """

    execute_query(query, tuple(params))
    return {"message": "Event updated successfully"}

# Soft delete event (Admin and Manager)
@router.delete("/{event_id}")
def delete_event(event_id: int, user=Depends(role_required("admin", "manager"))):
    existing = fetch_one("SELECT * FROM events WHERE event_id = %s AND is_deleted = 0", (event_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Event not found")

    execute_query("""
        UPDATE events SET is_deleted = 1, updated_at = %s, updated_by = %s WHERE event_id = %s
    """, (datetime.now(), user["name"], event_id))

    return {"message": "Event deleted successfully"}
