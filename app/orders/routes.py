from fastapi import APIRouter, HTTPException, Depends
from app.database import fetch_all, fetch_one, execute_query
from app.utils.auth import get_current_user
from datetime import datetime

router = APIRouter(prefix="/api/orders", tags=["Orders"])

# List user's store orders (Customer)
@router.get("/")
def list_orders(user=Depends(get_current_user)):
    orders = fetch_all("""
        SELECT order_id, franchise_id, product_id, total_amount, status, delivery_partner,
               delivery_address, payment_status, created_at
        FROM orders
        WHERE user_id = %s AND is_deleted = 0
        ORDER BY created_at DESC
    """, (user["user_id"],))
    return {"orders": orders}

# Create store order (Customer)
@router.post("/")
def create_order(
    franchise_id: int,
    items: list[dict],  # each dict: { product_id: int, quantity: int }
    delivery_address: str,
    user=Depends(get_current_user)
):
    if not items:
        raise HTTPException(status_code=400, detail="Order must contain at least one product")

    total_order_amount = 0
    # Validate products & calculate total
    for item in items:
        product_id = item.get("product_id")
        quantity = item.get("quantity", 0)
        if quantity <= 0:
            raise HTTPException(status_code=400, detail=f"Invalid quantity for product {product_id}")

        product = fetch_one("SELECT * FROM products WHERE product_id = %s AND is_deleted = 0", (product_id,))
        if not product:
            raise HTTPException(status_code=404, detail=f"Product {product_id} not found")

        if product["franchise_id"] != franchise_id:
            raise HTTPException(status_code=400, detail=f"Product {product_id} does not belong to franchise {franchise_id}")

        if product["stock_quantity"] < quantity:
            raise HTTPException(status_code=400, detail=f"Insufficient stock for product {product_id}")

        total_order_amount += product["price"] * quantity

    # Insert each order item as a separate order row (you may want to normalize with order + order_items tables for real apps)
    for item in items:
        product_id = item["product_id"]
        quantity = item["quantity"]
        product = fetch_one("SELECT price, stock_quantity FROM products WHERE product_id = %s", (product_id,))
        total_amount = product["price"] * quantity

        # Reduce stock quantity
        new_stock = product["stock_quantity"] - quantity
        execute_query("UPDATE products SET stock_quantity = %s WHERE product_id = %s", (new_stock, product_id))

        execute_query("""
            INSERT INTO orders
            (user_id, franchise_id, product_id, total_amount, status, payment_status, delivery_address, created_at)
            VALUES (%s, %s, %s, %s, 'placed', 'pending', %s, %s)
        """, (user["user_id"], franchise_id, product_id, total_amount, delivery_address, datetime.now()))

    return {"message": "Order placed successfully, pending payment"}

# Cancel an order (Customer)
@router.put("/{order_id}/cancel")
def cancel_order(order_id: int, user=Depends(get_current_user)):
    order = fetch_one("SELECT * FROM orders WHERE order_id = %s AND is_deleted = 0", (order_id,))
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order["user_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Unauthorized")

    if order["status"] == "cancelled":
        raise HTTPException(status_code=400, detail="Order already cancelled")

    # Update order status
    execute_query("""
        UPDATE orders SET status = 'cancelled', updated_at = %s WHERE order_id = %s
    """, (datetime.now(), order_id))

    # Optional: Restock the products
    product = fetch_one("SELECT stock_quantity FROM products WHERE product_id = %s", (order["product_id"],))
    new_stock = product["stock_quantity"] + 1  # Here you might want to restore the exact quantity; you can store quantity in order table or extend your schema
    execute_query("UPDATE products SET stock_quantity = %s WHERE product_id = %s", (new_stock, order["product_id"]))

    return {"message": "Order cancelled successfully"}
