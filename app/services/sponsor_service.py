# app/services/sponsor_service.py
import random

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.sponsor import Sponsor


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
