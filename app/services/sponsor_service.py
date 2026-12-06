# app/services/sponsor_service.py
import random
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.sponsor import Sponsor
from app.schemas.sponsor import SponsorCreate, SponsorUpdate


async def get_active_sponsor(session: AsyncSession) -> Sponsor | None:
    """Devuelve un auspiciante activo, ponderado por `weight`."""
    sponsors = (
        await session.execute(
            select(Sponsor).where(Sponsor.is_active.is_(True))
        )
    ).scalars().all()
    if not sponsors:
        return None

    weights = [max(s.weight, 1) for s in sponsors]
    return random.choices(list(sponsors), weights=weights, k=1)[0]


async def list_sponsors(session: AsyncSession) -> Sequence[Sponsor]:
    """Todos, incluidos los inactivos: es la vista de administración."""
    stmt = select(Sponsor).order_by(Sponsor.weight.desc(), Sponsor.id)
    return (await session.execute(stmt)).scalars().all()


async def get_sponsor(session: AsyncSession, sponsor_id: int) -> Sponsor | None:
    stmt = select(Sponsor).where(Sponsor.id == sponsor_id)
    return (await session.execute(stmt)).scalar_one_or_none()


async def create_sponsor(session: AsyncSession, payload: SponsorCreate) -> Sponsor:
    sponsor = Sponsor(**payload.model_dump())
    session.add(sponsor)
    await session.commit()
    await session.refresh(sponsor)
    return sponsor


async def update_sponsor(
    session: AsyncSession, sponsor: Sponsor, payload: SponsorUpdate
) -> Sponsor:
    # exclude_unset: solo toca los campos que vinieron en el request.
    for campo, valor in payload.model_dump(exclude_unset=True).items():
        setattr(sponsor, campo, valor)
    await session.commit()
    await session.refresh(sponsor)
    return sponsor


async def delete_sponsor(session: AsyncSession, sponsor: Sponsor) -> None:
    await session.delete(sponsor)
    await session.commit()
