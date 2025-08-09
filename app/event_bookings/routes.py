from fastapi import APIRouter, HTTPException, Depends
from app.database import fetch_all, fetch_one, execute_query
from app.utils.auth import get_current_user
from datetime import datetime

router = APIRouter(prefix="/api/event-bookings", tags=["Event Bookings"])

# List user’s event bookings (Customer)
@router.get("/")
def list_user_bookings(user=Depends(get_current_user)):
    bookings = fetch_all("""
        SELECT eb.booking_id, eb.event_id, e.event_date, e.start_time, e.end_time, eb.number_of_tickets,
               eb.total_amount, eb.status, eb.payment_status
        FROM event_bookings eb
        JOIN events e ON eb.event_id = e.event_id
        WHERE eb.user_id = %s AND eb.is_deleted = 0
        ORDER BY eb.created_at DESC
    """, (user["user_id"],))
    return {"bookings": bookings}

# Create new event booking (Customer)
@router.post("/")
def create_booking(event_id: int, number_of_tickets: int, user=Depends(get_current_user)):
    if number_of_tickets <= 0:
        raise HTTPException(status_code=400, detail="Invalid number of tickets")

    event = fetch_one("SELECT * FROM events WHERE event_id = %s AND is_deleted = 0", (event_id,))
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    # Check capacity
    booked_seats = fetch_one("""
        SELECT SUM(number_of_tickets) as total FROM event_bookings
        WHERE event_id = %s AND status = 'booked' AND is_deleted = 0
    """, (event_id,)) or {"total": 0}
    total_booked = booked_seats["total"] or 0
    available = event["capacity"] - total_booked
    if number_of_tickets > available:
        raise HTTPException(status_code=400, detail=f"Only {available} tickets available")

    # Calculate price - assuming activity price not directly linked here. You can extend if needed.
    # For simplicity, let's assume fixed price 100 per ticket for now
    price_per_ticket = 100.0
    total_amount = number_of_tickets * price_per_ticket

    execute_query("""
        INSERT INTO event_bookings
        (user_id, event_id, number_of_tickets, total_amount, status, payment_status, created_at, created_by)
        VALUES (%s, %s, %s, %s, 'booked', 'pending', %s, %s)
    """, (user["user_id"], event_id, number_of_tickets, total_amount, datetime.now(), user["name"]))

    return {"message": "Booking created successfully, pending payment"}

# Cancel a booking (Customer)
@router.put("/{booking_id}/cancel")
def cancel_booking(booking_id: int, user=Depends(get_current_user)):
    booking = fetch_one("SELECT * FROM event_bookings WHERE booking_id = %s AND is_deleted = 0", (booking_id,))
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking["user_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Unauthorized")

    if booking["status"] == "cancelled":
        raise HTTPException(status_code=400, detail="Booking already cancelled")

    execute_query("""
        UPDATE event_bookings SET status = 'cancelled', updated_at = %s, updated_by = %s WHERE booking_id = %s
    """, (datetime.now(), user["name"], booking_id))

    return {"message": "Booking cancelled successfully"}

# Reschedule booking (Customer)
@router.put("/{booking_id}/reschedule")
def reschedule_booking(booking_id: int, new_event_id: int, user=Depends(get_current_user)):
    booking = fetch_one("SELECT * FROM event_bookings WHERE booking_id = %s AND is_deleted = 0", (booking_id,))
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking["user_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Unauthorized")

    new_event = fetch_one("SELECT * FROM events WHERE event_id = %s AND is_deleted = 0", (new_event_id,))
    if not new_event:
        raise HTTPException(status_code=404, detail="New event not found")

    # Check capacity for new event
    booked_seats = fetch_one("""
        SELECT SUM(number_of_tickets) as total FROM event_bookings
        WHERE event_id = %s AND status = 'booked' AND is_deleted = 0
    """, (new_event_id,)) or {"total": 0}
    total_booked = booked_seats["total"] or 0
    available = new_event["capacity"] - total_booked
    if booking["number_of_tickets"] > available:
        raise HTTPException(status_code=400, detail=f"Only {available} tickets available in new event")

    # Update booking
    execute_query("""
        UPDATE event_bookings SET event_id = %s, status = 'rescheduled', updated_at = %s, updated_by = %s WHERE booking_id = %s
    """, (new_event_id, datetime.now(), user["name"], booking_id))

    return {"message": "Booking rescheduled successfully"}
