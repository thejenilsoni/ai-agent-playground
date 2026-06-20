"""Knowledge Base Pydantic schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class KnowledgeBaseCreate(BaseModel):
    """Schema for creating a knowledge base."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    embedding_model: str = Field(default="text-embedding-3-small")
    chunk_size: int = Field(default=1000, ge=100, le=10000)
    chunk_overlap: int = Field(default=200, ge=0, le=2000)


class KBDocumentsResponse(BaseModel):
    """Schema for document response."""

    id: str
    kb_id: str
    filename: str
    file_type: str
    file_size: int | None
    chunk_count: int
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class KnowledgeBaseResponse(BaseModel):
    """Schema for knowledge base response."""

    id: str
    name: str
    description: str | None
    embedding_model: str
    chunk_size: int
    chunk_overlap: int
    created_at: datetime
    documents: list[KBDocumentsResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}
