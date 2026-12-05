# app/api/v1/endpoints/players.py
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies.deps import get_current_active_superuser
from app.models.user import User
from app.schemas.player import PlayerCreate, PlayerResponse, PlayerUpdate
from app.services import player_service

router = APIRouter()


@router.get("/", response_model=list[PlayerResponse])
async def list_players(
    team_id: Optional[int] = Query(None, gt=0),
    only_active: bool = Query(True),
    db: AsyncSession = Depends(get_db),
):
    """Lista el plantel, opcionalmente filtrado por equipo. **Público.**"""
    return await player_service.list_players(
        db, team_id=team_id, only_active=only_active
    )


@router.get("/{player_id}", response_model=PlayerResponse)
async def get_player(player_id: int, db: AsyncSession = Depends(get_db)):
    """Detalle de un jugador. **Público.**"""
    player = await player_service.get_player(db, player_id)
    if player is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Jugador {player_id} no encontrado.",
        )
    return player


@router.post("/", response_model=PlayerResponse, status_code=status.HTTP_201_CREATED)
async def create_player(
    payload: PlayerCreate,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_active_superuser),
):
    """Agrega un jugador al plantel. **Solo superusuarios.**"""
    try:
        return await player_service.create_player(db, payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )


@router.patch("/{player_id}", response_model=PlayerResponse)
async def update_player(
    player_id: int,
    payload: PlayerUpdate,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_active_superuser),
):
    """Actualiza un jugador (parcial). **Solo superusuarios.**"""
    player = await player_service.get_player(db, player_id)
    if player is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Jugador {player_id} no encontrado.",
        )
    try:
        return await player_service.update_player(db, player, payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )


@router.delete("/{player_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_player(
    player_id: int,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_active_superuser),
):
    """Elimina un jugador. **Solo superusuarios.**"""
    player = await player_service.get_player(db, player_id)
    if player is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Jugador {player_id} no encontrado.",
        )
    await player_service.delete_player(db, player)
