from sqlalchemy import text

from fastapi import APIRouter

from app.db.session import engine

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    payload = {"status": "ok"}
    if engine is None:
        payload["db"] = "unavailable"
        return payload
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        payload["db"] = "ok"
    except Exception as e:
        payload["db"] = "error"
        payload["db_error"] = str(e)
    return payload
