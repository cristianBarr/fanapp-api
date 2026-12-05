# app/services/community_service.py
from typing import Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.community import CommunityLike, CommunityPost
from app.schemas.community import CommunityPostCreate


async def list_posts(
    session: AsyncSession,
    *,
    kind: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[int, Sequence[CommunityPost]]:
    filters = [CommunityPost.is_hidden.is_(False)]
    if kind:
        filters.append(CommunityPost.kind == kind)

    total_stmt = select(func.count()).select_from(CommunityPost)
    stmt = (
        select(CommunityPost)
        .options(selectinload(CommunityPost.author))
        .order_by(CommunityPost.created_at.desc(), CommunityPost.id.desc())
        .limit(limit)
        .offset(offset)
    )
    for condition in filters:
        total_stmt = total_stmt.where(condition)
        stmt = stmt.where(condition)

    total = (await session.execute(total_stmt)).scalar_one()
    items = (await session.execute(stmt)).scalars().all()
    return total, items


async def create_post(
    session: AsyncSession, payload: CommunityPostCreate, author_id: int
) -> CommunityPost:
    post = CommunityPost(**payload.model_dump(), author_id=author_id)
    session.add(post)
    await session.commit()
    stmt = (
        select(CommunityPost)
        .options(selectinload(CommunityPost.author))
        .where(CommunityPost.id == post.id)
    )
    return (await session.execute(stmt)).scalar_one()


async def get_post(session: AsyncSession, post_id: int) -> CommunityPost | None:
    stmt = (
        select(CommunityPost)
        .options(selectinload(CommunityPost.author))
        .where(CommunityPost.id == post_id)
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def toggle_like(
    session: AsyncSession, post: CommunityPost, user_id: int
) -> tuple[bool, int]:
    existing = (
        await session.execute(
            select(CommunityLike).where(
                CommunityLike.post_id == post.id,
                CommunityLike.user_id == user_id,
            )
        )
    ).scalar_one_or_none()

    if existing is None:
        session.add(CommunityLike(post_id=post.id, user_id=user_id))
        post.likes_count = (post.likes_count or 0) + 1
        liked = True
    else:
        await session.delete(existing)
        post.likes_count = max((post.likes_count or 0) - 1, 0)
        liked = False

    await session.commit()
    return liked, post.likes_count


async def liked_ids(
    session: AsyncSession, post_ids: list[int], user_id: int
) -> set[int]:
    if not post_ids:
        return set()
    rows = await session.execute(
        select(CommunityLike.post_id).where(
            CommunityLike.user_id == user_id,
            CommunityLike.post_id.in_(post_ids),
        )
    )
    return {row[0] for row in rows}


async def delete_post(session: AsyncSession, post: CommunityPost) -> None:
    await session.delete(post)
    await session.commit()


async def toggle_attend(
    session: AsyncSession, post: CommunityPost, user_id: int
) -> tuple[bool, int]:
    from app.models.community_extra import CommunityAttendee

    existing = (
        await session.execute(
            select(CommunityAttendee).where(
                CommunityAttendee.post_id == post.id,
                CommunityAttendee.user_id == user_id,
            )
        )
    ).scalar_one_or_none()

    if existing is None:
        session.add(CommunityAttendee(post_id=post.id, user_id=user_id))
        post.attendees_count = (post.attendees_count or 0) + 1
        attending = True
    else:
        await session.delete(existing)
        post.attendees_count = max((post.attendees_count or 0) - 1, 0)
        attending = False

    await session.commit()
    return attending, post.attendees_count


async def attending_ids(
    session: AsyncSession, post_ids: list[int], user_id: int
) -> set[int]:
    from app.models.community_extra import CommunityAttendee

    if not post_ids:
        return set()
    rows = await session.execute(
        select(CommunityAttendee.post_id).where(
            CommunityAttendee.user_id == user_id,
            CommunityAttendee.post_id.in_(post_ids),
        )
    )
    return {row[0] for row in rows}


async def report_post(
    session: AsyncSession, post: CommunityPost, user_id: int, reason: str
) -> None:
    from app.models.community_extra import CommunityReport

    session.add(
        CommunityReport(post_id=post.id, reporter_id=user_id, reason=reason)
    )
    await session.commit()


async def list_reports(session: AsyncSession) -> Sequence:
    from app.models.community_extra import CommunityReport

    stmt = (
        select(CommunityReport)
        .order_by(CommunityReport.created_at.desc())
        .limit(200)
    )
    return (await session.execute(stmt)).scalars().all()


async def set_hidden(
    session: AsyncSession, post: CommunityPost, hidden: bool
) -> CommunityPost:
    post.is_hidden = hidden
    await session.commit()
    return post
