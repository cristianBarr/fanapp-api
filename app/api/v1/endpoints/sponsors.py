# app/api/v1/endpoints/sponsors.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.sponsor import SponsorResponse
from app.services import sponsor_service

router = APIRouter()


@router.get("/active", response_model=SponsorResponse | None)
async def get_active_sponsor(db: AsyncSession = Depends(get_db)):
    """Auspiciante activo para la franja de publicidad. **Público.**"""
    return await sponsor_service.get_active_sponsor(db)
