# app/schemas/sponsor.py
from typing import Optional

from pydantic import BaseModel, Field


class SponsorResponse(BaseModel):
    id: int
    name: str
    tagline: str | None = None
    cta_label: str
    cta_url: str | None = None
    image_url: str | None = None

    model_config = {"from_attributes": True}


class SponsorCreate(BaseModel):
    """Alta de auspiciante. Solo superusuarios."""

    name: str = Field(..., min_length=2, max_length=120)
    tagline: Optional[str] = Field(None, max_length=200)
    cta_label: str = Field("Ver más", max_length=60)
    cta_url: Optional[str] = Field(None, max_length=500)
    image_url: Optional[str] = Field(None, max_length=500)
    # Peso relativo: si hay varios activos, el que más peso tiene sale más seguido.
    weight: int = Field(1, ge=1, le=100)
    is_active: bool = True


class SponsorUpdate(BaseModel):
    """Actualización parcial: se manda solo lo que cambia."""

    name: Optional[str] = Field(None, min_length=2, max_length=120)
    tagline: Optional[str] = Field(None, max_length=200)
    cta_label: Optional[str] = Field(None, max_length=60)
    cta_url: Optional[str] = Field(None, max_length=500)
    image_url: Optional[str] = Field(None, max_length=500)
    weight: Optional[int] = Field(None, ge=1, le=100)
    is_active: Optional[bool] = None
