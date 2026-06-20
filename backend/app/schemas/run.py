"""Run Pydantic schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class TraceStep(BaseModel):
    """A single step in the execution trace."""

    node_id: str
    node_type: str
    step: int
    status: str  # started, completed, error
    input_data: Any | None = None
    output_data: Any | None = None
    error: str | None = None
    duration_ms: int | None = None


class RunCreate(BaseModel):
    """Schema for starting a new run."""

    agent_id: str
    input_text: str
    api_keys: dict[str, str] = Field(default_factory=dict)


class RunCompareRequest(BaseModel):
    """Schema for comparing multiple agents on the same input."""

    agent_ids: list[str] = Field(..., min_length=2, max_length=4)
    input_text: str
    api_keys: dict[str, str] = Field(default_factory=dict)


class RunResponse(BaseModel):
    """Schema for run response."""

    id: str
    agent_id: str
    status: str
    input_text: str | None
    output_text: str | None
    trace_json: list[dict[str, Any]] | None
    llm_provider: str | None
    llm_model: str | None
    tokens_used: int | None
    latency_ms: int | None
    error_message: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
