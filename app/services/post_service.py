# app/services/post_service.py
import re
import unicodedata
from typing import Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.post import Post
from app.schemas.post import PostCreate, PostUpdate


def slugify(text: str) -> str:
    """Convierte un título en un slug URL-friendly.

    "¡Gol de San Lorenzo!" -> "gol-de-san-lorenzo"
    """
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", ascii_text).strip("-").lower()
    return slug or "post"


async def _slug_is_taken(
    session: AsyncSession, slug: str, exclude_id: int | None = None
) -> bool:
    stmt = select(Post.id).where(Post.slug == slug)
    if exclude_id is not None:
        stmt = stmt.where(Post.id != exclude_id)
    return (await session.execute(stmt)).scalar_one_or_none() is not None


async def _unique_slug(
    session: AsyncSession, base: str, exclude_id: int | None = None
) -> str:
    candidate = base
    suffix = 2
    while await _slug_is_taken(session, candidate, exclude_id):
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


async def create_post(
    session: AsyncSession, payload: PostCreate, author_id: int | None = None
) -> Post:
    slug = await _unique_slug(session, slugify(payload.title))
    post = Post(**payload.model_dump(), slug=slug, author_id=author_id)
    session.add(post)
    await session.commit()
    await session.refresh(post)
    return post


async def list_posts(
    session: AsyncSession,
    *,
    category: str | None = None,
    include_unpublished: bool = False,
    limit: int = 20,
    offset: int = 0,
) -> tuple[int, Sequence[Post]]:
    filters = []
    if category:
        filters.append(Post.category == category)
    if not include_unpublished:
        filters.append(Post.is_published.is_(True))

    total_stmt = select(func.count()).select_from(Post)
    stmt = (
        select(Post)
        .order_by(Post.published_at.desc(), Post.id.desc())
        .limit(limit)
        .offset(offset)
    )
    for condition in filters:
        total_stmt = total_stmt.where(condition)
        stmt = stmt.where(condition)

    total = (await session.execute(total_stmt)).scalar_one()
    items = (await session.execute(stmt)).scalars().all()
    return total, items


async def get_post(session: AsyncSession, post_id: int) -> Post | None:
    stmt = select(Post).where(Post.id == post_id)
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_post_by_slug(session: AsyncSession, slug: str) -> Post | None:
    stmt = select(Post).where(Post.slug == slug)
    return (await session.execute(stmt)).scalar_one_or_none()


async def update_post(
    session: AsyncSession, post: Post, payload: PostUpdate
) -> Post:
    updates = payload.model_dump(exclude_unset=True)
    if updates.get("title"):
        updates["slug"] = await _unique_slug(
            session, slugify(updates["title"]), exclude_id=post.id
        )
    for field, value in updates.items():
        setattr(post, field, value)
    await session.commit()
    await session.refresh(post)
    return post


async def delete_post(session: AsyncSession, post: Post) -> None:
    await session.delete(post)
    await session.commit()
