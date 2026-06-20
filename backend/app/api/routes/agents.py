"""Agent CRUD routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.agent import Agent
from app.schemas.agent import AgentCreate, AgentResponse, AgentUpdate

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.get("", response_model=list[AgentResponse])
async def list_agents(db: AsyncSession = Depends(get_db)) -> list[Agent]:
    """List all saved agents."""
    result = await db.execute(select(Agent).order_by(Agent.updated_at.desc()))
    return list(result.scalars().all())


@router.post("", response_model=AgentResponse, status_code=201)
async def create_agent(agent_data: AgentCreate, db: AsyncSession = Depends(get_db)) -> Agent:
    """Create a new agent with the given graph configuration."""
    agent = Agent(
        name=agent_data.name,
        description=agent_data.description,
        graph_json=agent_data.graph_json.model_dump(),
        agent_type=agent_data.agent_type,
        tags=agent_data.tags,
    )
    db.add(agent)
    await db.flush()
    await db.refresh(agent)
    return agent


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(agent_id: str, db: AsyncSession = Depends(get_db)) -> Agent:
    """Get an agent by ID."""
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: str, agent_data: AgentUpdate, db: AsyncSession = Depends(get_db)
) -> Agent:
    """Update an existing agent."""
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    if agent_data.name is not None:
        agent.name = agent_data.name
    if agent_data.description is not None:
        agent.description = agent_data.description
    if agent_data.graph_json is not None:
        agent.graph_json = agent_data.graph_json.model_dump()
    if agent_data.agent_type is not None:
        agent.agent_type = agent_data.agent_type
    if agent_data.tags is not None:
        agent.tags = agent_data.tags

    await db.flush()
    await db.refresh(agent)
    return agent


@router.delete("/{agent_id}", status_code=204)
async def delete_agent(agent_id: str, db: AsyncSession = Depends(get_db)) -> None:
    """Delete an agent by ID."""
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    await db.delete(agent)


@router.post("/{agent_id}/duplicate", response_model=AgentResponse, status_code=201)
async def duplicate_agent(agent_id: str, db: AsyncSession = Depends(get_db)) -> Agent:
    """Clone an existing agent."""
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    original = result.scalar_one_or_none()
    if not original:
        raise HTTPException(status_code=404, detail="Agent not found")

    clone = Agent(
        name=f"{original.name} (Copy)",
        description=original.description,
        graph_json=original.graph_json,
        agent_type=original.agent_type,
        tags=original.tags.copy() if original.tags else [],
    )
    db.add(clone)
    await db.flush()
    await db.refresh(clone)
    return clone
