# app/schemas/player.py
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.team import TeamMini

POSITIONS = ("GK", "DF", "MF", "FW")


class PlayerBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    position: str = Field("MF", max_length=20)
    shirt_number: Optional[int] = Field(None, ge=1, le=99)
    nationality: Optional[str] = Field(None, max_length=60)
    birth_date: Optional[date] = None
    photo_url: Optional[str] = Field(None, max_length=500)
    is_active: bool = True


class PlayerCreate(PlayerBase):
    team_id: int = Field(..., gt=0)


class PlayerUpdate(BaseModel):
    team_id: Optional[int] = Field(None, gt=0)
    name: Optional[str] = Field(None, min_length=2, max_length=120)
    position: Optional[str] = Field(None, max_length=20)
    shirt_number: Optional[int] = Field(None, ge=1, le=99)
    nationality: Optional[str] = Field(None, max_length=60)
    birth_date: Optional[date] = None
    photo_url: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None


class PlayerResponse(PlayerBase):
    id: int
    team_id: int
    team: Optional[TeamMini] = None
    created_at: datetime

    model_config = {"from_attributes": True}
