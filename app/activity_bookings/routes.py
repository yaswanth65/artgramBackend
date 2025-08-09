from fastapi import APIRouter, HTTPException, Depends
from app.database import fetch_all, fetch_one, execute_query
from app.utils.auth import get_current_user
from datetime import datetime

router = APIRouter(prefix="/api/activity-bookings", tags=["Activity Bookings"])

# List user’s activity bookings (Customer)
@router.get("/")
def list_user_activity_bookings(user=Depends(get_current_user)):
    bookings = fetch_all("""
        SELECT ab.booking_id, ab.activty_id, a.name as activity_name, ab.total_amount, ab.status, ab.payment_status,
               ab.created_at
        FROM activity_bookings ab
        JOIN activities a ON ab.activty_id = a.activity_id
        WHERE ab.user_id = %s AND ab.is_deleted = 0
        ORDER BY ab.created_at DESC
    """, (user["user_id"],))
    return {"bookings": bookings}

# Create new activity booking (Customer)
@router.post("/")
def create_activity_booking(activity_id: int, number_of_people: int, user=Depends(get_current_user)):
    if number_of_people <= 0:
        raise HTTPException(status_code=400, detail="Invalid number of people")

    activity = fetch_one("SELECT * FROM activities WHERE activity_id = %s AND is_deleted = 0", (activity_id,))
    if not activity:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Calculate total amount (price_per_person * number_of_people)
    total_amount = activity["price_per_person"] * number_of_people

    execute_query("""
        INSERT INTO activity_bookings
        (user_id, activty_id, total_amount, status, payment_status, created_at, created_by)
        VALUES (%s, %s, %s, 'booked', 'pending', %s, %s)
    """, (user["user_id"], activity_id, total_amount, datetime.now(), user["name"]))

    return {"message": "Activity booking created successfully, pending payment"}

# Cancel activity booking (Customer)
@router.put("/{booking_id}/cancel")
def cancel_activity_booking(booking_id: int, user=Depends(get_current_user)):
    booking = fetch_one("SELECT * FROM activity_bookings WHERE booking_id = %s AND is_deleted = 0", (booking_id,))
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking["user_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Unauthorized")

    if booking["status"] == "cancelled":
        raise HTTPException(status_code=400, detail="Booking already cancelled")

    execute_query("""
        UPDATE activity_bookings SET status = 'cancelled', updated_at = %s, updated_by = %s WHERE booking_id = %s
    """, (datetime.now(), user["name"], booking_id))

    return {"message": "Activity booking cancelled successfully"}

# Reschedule activity booking (Customer)
@router.put("/{booking_id}/reschedule")
def reschedule_activity_booking(booking_id: int, new_activity_id: int, user=Depends(get_current_user)):
    booking = fetch_one("SELECT * FROM activity_bookings WHERE booking_id = %s AND is_deleted = 0", (booking_id,))
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking["user_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Unauthorized")

    new_activity = fetch_one("SELECT * FROM activities WHERE activity_id = %s AND is_deleted = 0", (new_activity_id,))
    if not new_activity:
        raise HTTPException(status_code=404, detail="New activity not found")

    # Recalculate total amount for new activity (using previous booking count)
    # Since original booking does not store number_of_people, we can’t rescale this properly.
    # So here we simply keep total_amount same or require number_of_people in input? For now, keep total_amount unchanged.

    execute_query("""
        UPDATE activity_bookings SET activty_id = %s, status = 'rescheduled', updated_at = %s, updated_by = %s WHERE booking_id = %s
    """, (new_activity_id, datetime.now(), user["name"], booking_id))

    return {"message": "Activity booking rescheduled successfully"}
