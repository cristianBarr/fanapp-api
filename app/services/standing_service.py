# app/services/standing_service.py
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.standing import Standing
from app.models.team import Team
from app.schemas.standing import StandingUpsert


async def list_standings(session: AsyncSession) -> Sequence[Standing]:
    stmt = (
        select(Standing)
        .options(selectinload(Standing.team))
        .order_by(
            Standing.position.asc(),
            Standing.points.desc(),
            (Standing.goals_for - Standing.goals_against).desc(),
        )
    )
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_by_team(session: AsyncSession, team_id: int) -> Standing | None:
    stmt = (
        select(Standing)
        .options(selectinload(Standing.team))
        .where(Standing.team_id == team_id)
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def upsert_standing(
    session: AsyncSession, team_id: int, payload: StandingUpsert
) -> Standing:
    team = (
        await session.execute(select(Team.id).where(Team.id == team_id))
    ).scalar_one_or_none()
    if team is None:
        raise ValueError(f"Equipo {team_id} inexistente")

    row = await get_by_team(session, team_id)
    values = payload.model_dump()

    if row is None:
        row = Standing(team_id=team_id, **values)
        session.add(row)
    else:
        for field, value in values.items():
            setattr(row, field, value)

    await session.commit()
    refreshed = await get_by_team(session, team_id)
    return refreshed  # type: ignore[return-value]
