# app/services/player_service.py
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.player import Player
from app.models.team import Team
from app.schemas.player import PlayerCreate, PlayerUpdate


async def _ensure_team(session: AsyncSession, team_id: int) -> None:
    exists = (
        await session.execute(select(Team.id).where(Team.id == team_id))
    ).scalar_one_or_none()
    if exists is None:
        raise ValueError(f"Equipo {team_id} inexistente")


async def create_player(session: AsyncSession, payload: PlayerCreate) -> Player:
    await _ensure_team(session, payload.team_id)
    player = Player(**payload.model_dump())
    session.add(player)
    await session.commit()
    return await get_player(session, player.id)  # type: ignore[return-value]


async def list_players(
    session: AsyncSession,
    *,
    team_id: int | None = None,
    only_active: bool = True,
) -> Sequence[Player]:
    stmt = select(Player).options(selectinload(Player.team)).order_by(
        Player.shirt_number.asc().nulls_last(), Player.name.asc()
    )
    if team_id is not None:
        stmt = stmt.where(Player.team_id == team_id)
    if only_active:
        stmt = stmt.where(Player.is_active.is_(True))
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_player(session: AsyncSession, player_id: int) -> Player | None:
    stmt = (
        select(Player)
        .options(selectinload(Player.team))
        .where(Player.id == player_id)
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def update_player(
    session: AsyncSession, player: Player, payload: PlayerUpdate
) -> Player:
    updates = payload.model_dump(exclude_unset=True)
    if "team_id" in updates and updates["team_id"] is not None:
        await _ensure_team(session, updates["team_id"])
    for field, value in updates.items():
        setattr(player, field, value)
    await session.commit()
    return await get_player(session, player.id)  # type: ignore[return-value]


async def delete_player(session: AsyncSession, player: Player) -> None:
    await session.delete(player)
    await session.commit()
