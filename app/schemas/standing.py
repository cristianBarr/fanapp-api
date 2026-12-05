# app/schemas/standing.py
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.team import TeamMini


class StandingBase(BaseModel):
    position: int = Field(0, ge=0)
    played: int = Field(0, ge=0)
    won: int = Field(0, ge=0)
    drawn: int = Field(0, ge=0)
    lost: int = Field(0, ge=0)
    goals_for: int = Field(0, ge=0)
    goals_against: int = Field(0, ge=0)
    points: int = Field(0, ge=0)


class StandingUpsert(StandingBase):
    """Alta o actualización de una fila para un equipo."""


class StandingResponse(StandingBase):
    id: int
    team_id: int
    team: Optional[TeamMini] = None
    goal_difference: int = 0
    updated_at: datetime

    model_config = {"from_attributes": True}
