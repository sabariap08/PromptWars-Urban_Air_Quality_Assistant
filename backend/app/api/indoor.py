"""Indoor audit route."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api._housing_fields import housing_record
from app.api.deps import Services, get_services
from app.schemas.api import IndoorAuditOut, IndoorAuditRequest

router = APIRouter(prefix="/indoor", tags=["indoor"])


@router.post("/audit", response_model=IndoorAuditOut)
async def audit(
    payload: IndoorAuditRequest, services: Services = Depends(get_services)
) -> IndoorAuditOut:
    """Audit indoor sources for submitted housing and return ranked fixes."""
    result = await services.indoor.audit(
        housing_record(payload.housing), payload.lat, payload.lon, payload.timezone
    )
    return IndoorAuditOut.model_validate(result)
