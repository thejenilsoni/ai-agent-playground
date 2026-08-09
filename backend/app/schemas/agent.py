"""Agent Pydantic schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class NodeConfig(BaseModel):
    """Configuration for a single node in the agent graph."""

    id: str
    type: (
        str  # prompt_template, llm_call, tool, rag_retriever, condition, output, multi_agent_router
    )
    position: dict[str, float] = Field(default_factory=lambda: {"x": 0.0, "y": 0.0})
    data: dict[str, Any] = Field(default_factory=dict)


class EdgeConfig(BaseModel):
    """Configuration for an edge connecting two nodes."""

    id: str
    source: str
    target: str
    sourceHandle: str | None = None  # noqa: N815 - matches frontend edge JSON shape
    targetHandle: str | None = None  # noqa: N815 - matches frontend edge JSON shape


class GraphConfig(BaseModel):
    """Full graph configuration for an agent."""

    nodes: list[NodeConfig] = Field(default_factory=list)
    edges: list[EdgeConfig] = Field(default_factory=list)


class AgentCreate(BaseModel):
    """Schema for creating a new agent."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    graph_json: GraphConfig
    agent_type: str = Field(default="text", pattern="^(text|tool_using|multi_agent|rag)$")
    tags: list[str] = Field(default_factory=list)


class AgentUpdate(BaseModel):
    """Schema for updating an existing agent."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    graph_json: GraphConfig | None = None
    agent_type: str | None = Field(default=None, pattern="^(text|tool_using|multi_agent|rag)$")
    tags: list[str] | None = None


class AgentResponse(BaseModel):
    """Schema for agent response."""

    id: str
    name: str
    description: str | None
    graph_json: dict[str, Any]
    agent_type: str
    created_at: datetime
    updated_at: datetime
    is_template: bool
    tags: list[str]

    model_config = {"from_attributes": True}
