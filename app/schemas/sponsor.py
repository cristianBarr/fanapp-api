# app/schemas/sponsor.py
from pydantic import BaseModel


class SponsorResponse(BaseModel):
    id: int
    name: str
    tagline: str | None = None
    cta_label: str
    cta_url: str | None = None
    image_url: str | None = None

    model_config = {"from_attributes": True}
