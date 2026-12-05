# app/schemas/community.py
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, model_validator

KINDS = ("general", "juntada")
PLANS = ("fiesta", "cine", "futbol", "videojuegos", "otro")
ROOM_CATEGORIES = ("partidos", "fichajes", "torneos", "plantel", "elecciones", "general")


class RoomCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=80)
    description: Optional[str] = Field(None, max_length=200)
    category: str = Field("general", max_length=30)


class RoomResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    category: str
    posts_count: int
    created_by: int
    created_at: datetime

    model_config = {"from_attributes": True}


class CommunityPostBase(BaseModel):
    body: str = Field(..., min_length=2, max_length=500)
    kind: str = Field("general", max_length=20)
    room_id: Optional[int] = Field(None, gt=0)

    # Datos de la juntada
    plan: Optional[str] = Field(None, max_length=30)
    place: Optional[str] = Field(None, max_length=120)
    scheduled_at: Optional[datetime] = None
    requirements: Optional[str] = Field(None, max_length=500)
    contribution: Optional[str] = Field(None, max_length=200)

    match_id: Optional[int] = Field(None, gt=0)


class CommunityPostCreate(CommunityPostBase):
    """Validación estricta solo al crear: las publicaciones viejas
    (o datos incompletos) tienen que poder leerse igual."""

    @model_validator(mode="after")
    def _validate_juntada(self):
        if self.kind not in KINDS:
            raise ValueError("kind debe ser 'general' o 'juntada'")

        if self.kind == "juntada":
            if not self.place or not self.place.strip():
                raise ValueError("La juntada necesita una dirección.")
            if self.scheduled_at is None:
                raise ValueError("La juntada necesita fecha y hora.")
        return self


class CommunityPostResponse(CommunityPostBase):
    id: int
    author_id: int
    author_name: str
    likes_count: int
    liked_by_me: bool = False
    attendees_count: int = 0
    attending: bool = False
    created_at: datetime

    model_config = {"from_attributes": True}


class CommunityListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[CommunityPostResponse]


class LikeResponse(BaseModel):
    liked: bool
    likes_count: int


class AttendResponse(BaseModel):
    attending: bool
    attendees_count: int


class ReportCreate(BaseModel):
    reason: str = Field(..., min_length=5, max_length=300)


class ReportResponse(BaseModel):
    id: int
    post_id: int
    reporter_id: int
    reason: str
    created_at: datetime

    model_config = {"from_attributes": True}


class HideRequest(BaseModel):
    hidden: bool = True
