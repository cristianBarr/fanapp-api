# app/api/v1/endpoints/standings.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies.deps import get_current_active_superuser
from app.models.user import User
from app.schemas.standing import StandingResponse, StandingUpsert
from app.services import standing_service

router = APIRouter()


@router.get("/", response_model=list[StandingResponse])
async def list_standings(db: AsyncSession = Depends(get_db)):
    """Tabla de posiciones ordenada. **Público.**"""
    return await standing_service.list_standings(db)


@router.put("/{team_id}", response_model=StandingResponse)
async def upsert_standing(
    team_id: int,
    payload: StandingUpsert,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_active_superuser),
):
    """Crea o actualiza la fila de un equipo en la tabla. **Solo superusuarios.**"""
    try:
        return await standing_service.upsert_standing(db, team_id, payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )
