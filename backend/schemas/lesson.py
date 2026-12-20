"""Pydantic schemas for lesson management."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LessonCreateRequest(BaseModel):
    """Payload to create a lesson in a course."""

    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(default="", max_length=50000)
    video_url: Optional[str] = Field(default=None, max_length=500)
    document_url: Optional[str] = Field(default=None, max_length=500)
    position: Optional[int] = Field(default=None, ge=1)
    is_published: bool = True


class LessonUpdateRequest(BaseModel):
    """Partial update payload for an existing lesson."""

    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    content: Optional[str] = Field(default=None, max_length=50000)
    video_url: Optional[str] = Field(default=None, max_length=500)
    document_url: Optional[str] = Field(default=None, max_length=500)
    position: Optional[int] = Field(default=None, ge=1)
    is_published: Optional[bool] = None


class LessonResponse(BaseModel):
    """Lesson representation returned by API endpoints."""

    id: int
    course_id: int
    title: str
    content: str
    video_url: Optional[str] = None
    document_url: Optional[str] = None
    position: int
    is_published: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
