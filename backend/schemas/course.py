"""Pydantic schemas for course management."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

CourseStatus = Literal["draft", "published", "archived"]
CourseLevel = Literal["beginner", "intermediate", "advanced"]


class CourseCreateRequest(BaseModel):
    """Payload to create a new course."""

    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(default="", max_length=5000)
    category: str = Field(default="General", min_length=2, max_length=100)
    level: CourseLevel = "beginner"
    thumbnail_url: Optional[str] = Field(default=None, max_length=500)
    status: CourseStatus = "draft"


class CourseUpdateRequest(BaseModel):
    """Partial update payload for a course."""

    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    description: Optional[str] = Field(default=None, max_length=5000)
    category: Optional[str] = Field(default=None, min_length=2, max_length=100)
    level: Optional[CourseLevel] = None
    thumbnail_url: Optional[str] = Field(default=None, max_length=500)
    status: Optional[CourseStatus] = None


class CourseResponse(BaseModel):
    """Course representation with summary metadata."""

    id: int
    title: str
    description: str
    category: str
    level: str
    instructor_id: int
    instructor_name: str = ""
    thumbnail_url: Optional[str] = None
    status: str
    lesson_count: int = 0
    published_lesson_count: int = 0
    enrollment_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
