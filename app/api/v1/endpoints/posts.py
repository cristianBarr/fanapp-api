# app/api/v1/endpoints/posts.py
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies.deps import get_current_active_superuser
from app.models.user import User
from app.schemas.post import PostCreate, PostListResponse, PostResponse, PostUpdate
from app.services import post_service

router = APIRouter()


@router.get("/", response_model=PostListResponse)
async def list_posts(
    category: Optional[str] = Query(None, max_length=50),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """Lista las noticias publicadas, más recientes primero. **Público.**"""
    total, items = await post_service.list_posts(
        db, category=category, limit=limit, offset=offset
    )
    return PostListResponse(total=total, limit=limit, offset=offset, items=items)


@router.get("/slug/{slug}", response_model=PostResponse)
async def get_post_by_slug(slug: str, db: AsyncSession = Depends(get_db)):
    """Busca una noticia por slug. **Público.**"""
    post = await post_service.get_post_by_slug(db, slug)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Noticia '{slug}' no encontrada.",
        )
    return post


@router.get("/{post_id}", response_model=PostResponse)
async def get_post(post_id: int, db: AsyncSession = Depends(get_db)):
    """Busca una noticia por ID. **Público.**"""
    post = await post_service.get_post(db, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Noticia {post_id} no encontrada.",
        )
    return post


@router.post("/", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    payload: PostCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_superuser),
):
    """Crea una noticia. **Solo superusuarios.**"""
    return await post_service.create_post(db, payload, author_id=current_user.id)


@router.patch("/{post_id}", response_model=PostResponse)
async def update_post(
    post_id: int,
    payload: PostUpdate,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_active_superuser),
):
    """Actualiza una noticia (parcial). **Solo superusuarios.**"""
    post = await post_service.get_post(db, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Noticia {post_id} no encontrada.",
        )
    return await post_service.update_post(db, post, payload)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: int,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_active_superuser),
):
    """Elimina una noticia. **Solo superusuarios.**"""
    post = await post_service.get_post(db, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Noticia {post_id} no encontrada.",
        )
    await post_service.delete_post(db, post)
