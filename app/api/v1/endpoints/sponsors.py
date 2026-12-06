# app/api/v1/endpoints/sponsors.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies.deps import get_current_active_superuser
from app.models.user import User
from app.schemas.sponsor import SponsorCreate, SponsorResponse, SponsorUpdate
from app.services import sponsor_service

router = APIRouter()


@router.get("/active", response_model=SponsorResponse | None)
async def get_active_sponsor(db: AsyncSession = Depends(get_db)):
    """Auspiciante activo para la franja de publicidad. **Público.**"""
    return await sponsor_service.get_active_sponsor(db)


@router.get("/", response_model=list[SponsorResponse])
async def list_sponsors(
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_active_superuser),
):
    """Todos los auspiciantes, incluidos los inactivos. **Solo superusuarios.**"""
    return await sponsor_service.list_sponsors(db)


@router.post("/", response_model=SponsorResponse,
             status_code=status.HTTP_201_CREATED)
async def create_sponsor(
    payload: SponsorCreate,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_active_superuser),
):
    """Carga un auspiciante nuevo. **Solo superusuarios.**"""
    return await sponsor_service.create_sponsor(db, payload)


@router.patch("/{sponsor_id}", response_model=SponsorResponse)
async def update_sponsor(
    sponsor_id: int,
    payload: SponsorUpdate,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_active_superuser),
):
    """Actualiza un auspiciante (parcial). **Solo superusuarios.**"""
    sponsor = await sponsor_service.get_sponsor(db, sponsor_id)
    if sponsor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Auspiciante inexistente",
        )
    return await sponsor_service.update_sponsor(db, sponsor, payload)


@router.delete("/{sponsor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_sponsor(
    sponsor_id: int,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_active_superuser),
):
    """Borra un auspiciante. **Solo superusuarios.**

    Para dejar de mostrarlo sin perder el registro, usar PATCH is_active=false.
    """
    sponsor = await sponsor_service.get_sponsor(db, sponsor_id)
    if sponsor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Auspiciante inexistente",
        )
    await sponsor_service.delete_sponsor(db, sponsor)
