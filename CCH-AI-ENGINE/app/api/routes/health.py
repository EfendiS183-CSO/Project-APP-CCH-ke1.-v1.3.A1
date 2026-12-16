from typing import Literal, Optional

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.db_adapter import get_db_info

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    service: str
    status: Literal["ok"]
    db_driver: Optional[str] = None
    db_database: Optional[str] = None


@router.get("/", response_model=HealthResponse)
@router.get("/health", response_model=HealthResponse)
@router.get("/healthz", response_model=HealthResponse)
@router.get("/api/v1/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    info = get_db_info()
    return HealthResponse(
        service="cch-ai-engine",
        status="ok",
        db_driver=info["driver"],
        db_database=info["database"],
    )
