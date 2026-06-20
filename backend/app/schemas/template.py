"""Template Pydantic schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class TemplateCreate(BaseModel):
    """Schema for creating a template."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    graph_json: dict[str, Any]
    category: str = Field(default="custom")
    author: str | None = None


class TemplateResponse(BaseModel):
    """Schema for template response."""

    id: str
    name: str
    description: str | None
    graph_json: dict[str, Any]
    category: str
    author: str | None
    is_builtin: bool
    download_count: int
    created_at: datetime

    model_config = {"from_attributes": True}
