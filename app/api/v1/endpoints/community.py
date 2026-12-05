# app/api/v1/endpoints/community.py
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies.deps import (
    get_current_active_superuser,
    get_current_user,
    get_current_user_optional,
)
from app.models.user import User
from app.schemas.community import (
    AttendResponse,
    CommunityListResponse,
    CommunityPostCreate,
    CommunityPostResponse,
    HideRequest,
    LikeResponse,
    ReportCreate,
    ReportResponse,
    RoomCreate,
    RoomResponse,
)
from app.services import community_service

router = APIRouter()


@router.get("/posts", response_model=CommunityListResponse)
async def list_posts(
    kind: Optional[str] = Query(None, max_length=20),
    room_id: Optional[int] = Query(None, gt=0),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    """Muro de la comunidad. **Público** (si hay token, marca los likes propios)."""
    total, items = await community_service.list_posts(
        db, kind=kind, room_id=room_id, limit=limit, offset=offset
    )

    ids = [p.id for p in items]
    liked: set[int] = set()
    attending: set[int] = set()
    if current_user is not None:
        liked = await community_service.liked_ids(db, ids, current_user.id)
        attending = await community_service.attending_ids(
            db, ids, current_user.id
        )

    payload = []
    for post in items:
        data = CommunityPostResponse.model_validate(post)
        data.liked_by_me = post.id in liked
        data.attending = post.id in attending
        data.attendees_count = post.attendees_count or 0
        payload.append(data)

    return CommunityListResponse(
        total=total, limit=limit, offset=offset, items=payload
    )


@router.post(
    "/posts", response_model=CommunityPostResponse, status_code=status.HTTP_201_CREATED
)
async def create_post(
    payload: CommunityPostCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Publica en La Tribuna. **Requiere login.**"""
    try:
        return await community_service.create_post(db, payload, current_user.id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )


@router.get("/rooms", response_model=list[RoomResponse])
async def list_rooms(db: AsyncSession = Depends(get_db)):
    """Salas de debate de la comunidad. **Público.**"""
    return await community_service.list_rooms(db)


@router.post(
    "/rooms", response_model=RoomResponse, status_code=status.HTTP_201_CREATED
)
async def create_room(
    payload: RoomCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Crea una sala de debate. **Requiere login.**"""
    return await community_service.create_room(db, payload, current_user.id)


@router.get("/rooms/{room_id}", response_model=RoomResponse)
async def get_room(room_id: int, db: AsyncSession = Depends(get_db)):
    """Detalle de una sala. **Público.**"""
    room = await community_service.get_room(db, room_id)
    if room is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Sala {room_id} no encontrada.",
        )
    return room


@router.post("/posts/{post_id}/like", response_model=LikeResponse)
async def toggle_like(
    post_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Da o quita el "¡Vamos!" a una publicación. **Requiere login.**"""
    post = await community_service.get_post(db, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Publicación {post_id} no encontrada.",
        )
    liked, count = await community_service.toggle_like(db, post, current_user.id)
    return LikeResponse(liked=liked, likes_count=count)


@router.post("/posts/{post_id}/attend", response_model=AttendResponse)
async def toggle_attend(
    post_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Confirma o quita el "Me sumo" a una juntada. **Requiere login.**"""
    post = await community_service.get_post(db, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Publicación {post_id} no encontrada.",
        )
    attending, count = await community_service.toggle_attend(
        db, post, current_user.id
    )
    return AttendResponse(attending=attending, attendees_count=count)


@router.post(
    "/posts/{post_id}/report",
    status_code=status.HTTP_201_CREATED,
)
async def report_post(
    post_id: int,
    payload: ReportCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Denuncia una publicación. **Requiere login.**"""
    post = await community_service.get_post(db, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Publicación {post_id} no encontrada.",
        )
    await community_service.report_post(db, post, current_user.id, payload.reason)
    return {"ok": True}


@router.get("/reports", response_model=list[ReportResponse])
async def list_reports(
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_active_superuser),
):
    """Lista de denuncias para moderación. **Solo superusuarios.**"""
    return await community_service.list_reports(db)


@router.patch("/posts/{post_id}/hide", response_model=CommunityPostResponse)
async def hide_post(
    post_id: int,
    payload: HideRequest,
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_active_superuser),
):
    """Oculta o vuelve a mostrar una publicación. **Solo superusuarios.**"""
    post = await community_service.get_post(db, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Publicación {post_id} no encontrada.",
        )
    updated = await community_service.set_hidden(db, post, payload.hidden)
    return CommunityPostResponse.model_validate(updated)


@router.delete("/posts/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Borra una publicación propia (o cualquiera si es superusuario)."""
    post = await community_service.get_post(db, post_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Publicación {post_id} no encontrada.",
        )
    if post.author_id != current_user.id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo podés borrar tus propias publicaciones.",
        )
    await community_service.delete_post(db, post)
