from fastapi import APIRouter, Header, HTTPException, Query

from app.config import settings
from app.db.session import SessionLocal
from app.models.enquiry import Enquiry

router = APIRouter(prefix="/admin", tags=["admin"])

LIMIT_DEFAULT = 50
LIMIT_MAX = 100


def _check_admin_key(x_api_key: str | None) -> None:
    if not settings.admin_api_key:
        return
    if x_api_key != settings.admin_api_key:
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key")


@router.get("/enquiries")
def list_enquiries(
    limit: int = Query(default=LIMIT_DEFAULT, ge=1, le=LIMIT_MAX),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    """List enquiries (newest first). If ADMIN_API_KEY is set, X-API-Key header is required."""
    _check_admin_key(x_api_key)
    if SessionLocal is None:
        return {"enquiries": []}
    db = SessionLocal()
    try:
        rows = (
            db.query(Enquiry)
            .order_by(Enquiry.created_at.desc())
            .limit(limit)
            .all()
        )
        return {
            "enquiries": [
                {
                    "id": r.id,
                    "phone": r.phone,
                    "service": r.service,
                    "message": r.message,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in rows
            ]
        }
    finally:
        db.close()
