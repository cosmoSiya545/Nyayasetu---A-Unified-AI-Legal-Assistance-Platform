from fastapi import APIRouter

from app.schemas.common import StatusResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=StatusResponse)
def health_check():
    return {"status": "ok"}
