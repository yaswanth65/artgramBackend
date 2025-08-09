from fastapi import APIRouter, HTTPException, Depends
from app.database import fetch_all, fetch_one, execute_query
from app.utils.role_checker import role_required
from datetime import datetime

router = APIRouter(prefix="/api/products", tags=["Products"])

# List all products (Admin and Manager)
@router.get("/")
def list_products(user=Depends(role_required("admin", "manager"))):
    products = fetch_all("""
        SELECT product_id, name, description, price, franchise_id, stock_quantity, image_url, is_deleted
        FROM products
        WHERE is_deleted = 0
    """)
    return {"products": products}

# Create new product (Admin and Manager)
@router.post("/")
def create_product(
    name: str,
    description: str,
    price: float,
    franchise_id: int,
    stock_quantity: int,
    image_url: str = None,
    user=Depends(role_required("admin", "manager"))
):
    existing = fetch_one("SELECT * FROM products WHERE name = %s AND franchise_id = %s AND is_deleted = 0", (name, franchise_id))
    if existing:
        raise HTTPException(status_code=400, detail="Product already exists for this franchise")

    execute_query("""
        INSERT INTO products
        (name, description, price, franchise_id, stock_quantity, image_url, created_at, created_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (name, description, price, franchise_id, stock_quantity, image_url, datetime.now(), user["name"]))

    return {"message": "Product created successfully"}

# Update product (Admin and Manager)
@router.put("/{product_id}")
def update_product(
    product_id: int,
    name: str = None,
    description: str = None,
    price: float = None,
    franchise_id: int = None,
    stock_quantity: int = None,
    image_url: str = None,
    user=Depends(role_required("admin", "manager"))
):
    existing = fetch_one("SELECT * FROM products WHERE product_id = %s AND is_deleted = 0", (product_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Product not found")

    updates = []
    params = []
    if name:
        updates.append("name = %s")
        params.append(name)
    if description:
        updates.append("description = %s")
        params.append(description)
    if price is not None:
        updates.append("price = %s")
        params.append(price)
    if franchise_id is not None:
        updates.append("franchise_id = %s")
        params.append(franchise_id)
    if stock_quantity is not None:
        updates.append("stock_quantity = %s")
        params.append(stock_quantity)
    if image_url is not None:
        updates.append("image_url = %s")
        params.append(image_url)

    if not updates:
        raise HTTPException(status_code=400, detail="No update data provided")

    params.append(datetime.now())
    params.append(user["name"])
    params.append(product_id)

    query = f"""
        UPDATE products
        SET {', '.join(updates)}, updated_at = %s, updated_by = %s
        WHERE product_id = %s
    """
    execute_query(query, tuple(params))
    return {"message": "Product updated successfully"}

# Soft delete product (Admin and Manager)
@router.delete("/{product_id}")
def delete_product(product_id: int, user=Depends(role_required("admin", "manager"))):
    existing = fetch_one("SELECT * FROM products WHERE product_id = %s AND is_deleted = 0", (product_id,))
    if not existing:
        raise HTTPException(status_code=404, detail="Product not found")

    execute_query("""
        UPDATE products SET is_deleted = 1, updated_at = %s, updated_by = %s WHERE product_id = %s
    """, (datetime.now(), user["name"], product_id))

    return {"message": "Product deleted successfully"}
