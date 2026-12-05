# app/schemas/post.py
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class PostBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    summary: Optional[str] = Field(None, max_length=500)
    body: str = Field(..., min_length=10)
    image_url: Optional[str] = Field(None, max_length=500)
    category: str = Field("club", max_length=50)
    is_published: bool = True


class PostCreate(PostBase):
    pass


class PostUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=200)
    summary: Optional[str] = Field(None, max_length=500)
    body: Optional[str] = Field(None, min_length=10)
    image_url: Optional[str] = Field(None, max_length=500)
    category: Optional[str] = Field(None, max_length=50)
    is_published: Optional[bool] = None


class PostResponse(PostBase):
    id: int
    slug: str
    author_id: Optional[int] = None
    published_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class PostListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[PostResponse]
