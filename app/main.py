# app/main.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import route modules
from app.auth import routes as auth_routes
from app.users import routes as user_routes
from app.franchises import routes as franchise_routes
from app.activities import routes as activity_routes
from app.events import routes as events_routes
from app.event_bookings import routes as event_booking_routes
from app.activity_bookings import routes as activity_booking_routes
from app.products import routes as products_routes
from app.orders import routes as orders_routes
from app.dashboard import routes as dashboard_routes
from app.utils.role_checker import role_required
from app.logs import routes as logs_routes







app = FastAPI(
    title="FunZone API",
    version="1.0.0"
)

# ===== CORS Settings (allow frontend access) =====
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Change to your frontend domain in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===== Register Routes =====
app.include_router(auth_routes.router)
app.include_router(user_routes.router)
app.include_router(franchise_routes.router)
app.include_router(activity_routes.router)
app.include_router(events_routes.router)
app.include_router(event_booking_routes.router)
app.include_router(activity_booking_routes.router)
app.include_router(products_routes.router)
app.include_router(orders_routes.router)
app.include_router(dashboard_routes.router)
app.include_router(logs_routes.router)  



@app.get("/")
def root():
    return {"message": "Welcome to FunZone API"}
