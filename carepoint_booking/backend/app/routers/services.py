from fastapi import APIRouter

from ..config import settings

router = APIRouter(prefix="/api/services", tags=["services"])


@router.get("", response_model=list[str])
def list_services():
    """Services offered by the clinic (configured via SERVICES in .env)."""
    return settings.service_list
