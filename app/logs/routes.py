from fastapi import APIRouter, Depends
from app.utils.role_checker import role_required
from app.database import fetch_all

router = APIRouter(prefix="/api/logs", tags=["Logs"])

@router.get("/")
def get_logs(user=Depends(role_required("admin"))):
    logs = fetch_all("""
        SELECT log_id, log_type, message, created_at FROM logs ORDER BY created_at DESC LIMIT 100
    """)
    return {"logs": logs}
