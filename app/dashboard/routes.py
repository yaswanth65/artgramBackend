from fastapi import APIRouter, Depends
from app.utils.role_checker import role_required
from app.database import fetch_one, fetch_all
from datetime import datetime

router = APIRouter(prefix="/api", tags=["Dashboard"])

@router.get("/admin/dashboard")
def admin_dashboard(user=Depends(role_required("admin"))):
    total_franchises = fetch_one("SELECT COUNT(*) AS count FROM franchises WHERE is_deleted = 0")["count"]
    total_bookings = fetch_one("""
        SELECT COUNT(*) AS count FROM (
            SELECT booking_id FROM event_bookings WHERE is_deleted = 0
            UNION ALL
            SELECT booking_id FROM activity_bookings WHERE is_deleted = 0
        ) AS all_bookings
    """)["count"]
    earnings = fetch_one("""
        SELECT 
            COALESCE(SUM(total_amount), 0) AS earnings
        FROM (
            SELECT total_amount FROM event_bookings WHERE payment_status = 'paid' AND is_deleted = 0
            UNION ALL
            SELECT total_amount FROM activity_bookings WHERE payment_status = 'paid' AND is_deleted = 0
            UNION ALL
            SELECT total_amount FROM orders WHERE payment_status = 'paid' AND is_deleted = 0
        ) AS all_payments
    """)["earnings"]

    # Top-selling products (top 5)
    top_products = fetch_all("""
        SELECT p.name, COUNT(o.product_id) AS sold_count
        FROM orders o
        JOIN products p ON o.product_id = p.product_id
        WHERE o.is_deleted = 0 AND o.payment_status = 'paid'
        GROUP BY o.product_id
        ORDER BY sold_count DESC
        LIMIT 5
    """)

    # Recent activities (top 5 latest created activities)
    recent_activities = fetch_all("""
        SELECT name, created_at FROM activities WHERE is_deleted = 0 ORDER BY created_at DESC LIMIT 5
    """)

    return {
        "total_franchises": total_franchises,
        "total_bookings": total_bookings,
        "earnings_summary": earnings,
        "top_selling_products": top_products,
        "recent_activities": recent_activities
    }

@router.get("/manager/dashboard")
def manager_dashboard(user=Depends(role_required("manager"))):
    franchise_id = user.get("franchise_id")
    if not franchise_id:
        return {"error": "Franchise ID not associated with this manager"}

    bookings = fetch_one("""
        SELECT COUNT(*) AS total_bookings FROM (
            SELECT booking_id FROM event_bookings WHERE franchise_id = %s AND is_deleted = 0
            UNION ALL
            SELECT booking_id FROM activity_bookings WHERE franchise_id = %s AND is_deleted = 0
        ) AS franchise_bookings
    """, (franchise_id, franchise_id))["total_bookings"]

    earnings = fetch_one("""
        SELECT COALESCE(SUM(total_amount), 0) AS earnings FROM (
            SELECT total_amount FROM event_bookings WHERE franchise_id = %s AND payment_status = 'paid' AND is_deleted = 0
            UNION ALL
            SELECT total_amount FROM activity_bookings WHERE franchise_id = %s AND payment_status = 'paid' AND is_deleted = 0
            UNION ALL
            SELECT total_amount FROM orders WHERE franchise_id = %s AND payment_status = 'paid' AND is_deleted = 0
        ) AS franchise_payments
    """, (franchise_id, franchise_id, franchise_id))["earnings"]

    popular_products = fetch_all("""
        SELECT p.name, COUNT(o.product_id) AS sold_count
        FROM orders o
        JOIN products p ON o.product_id = p.product_id
        WHERE o.franchise_id = %s AND o.is_deleted = 0 AND o.payment_status = 'paid'
        GROUP BY o.product_id
        ORDER BY sold_count DESC
        LIMIT 5
    """, (franchise_id,))

    popular_activities = fetch_all("""
        SELECT a.name, COUNT(ab.booking_id) AS booking_count
        FROM activity_bookings ab
        JOIN activities a ON ab.activty_id = a.activity_id
        WHERE a.franchise_id = %s AND ab.is_deleted = 0
        GROUP BY ab.activty_id
        ORDER BY booking_count DESC
        LIMIT 5
    """, (franchise_id,))

    return {
        "franchise_id": franchise_id,
        "total_bookings": bookings,
        "earnings": earnings,
        "popular_products": popular_products,
        "popular_activities": popular_activities
    }
