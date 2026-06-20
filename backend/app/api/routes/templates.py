"""Template routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.agent import Agent
from app.models.template import Template
from app.schemas.agent import AgentResponse
from app.schemas.template import TemplateCreate, TemplateResponse

router = APIRouter(prefix="/api/templates", tags=["templates"])


@router.get("", response_model=list[TemplateResponse])
async def list_templates(
    category: str | None = None, db: AsyncSession = Depends(get_db)
) -> list[Template]:
    """List all templates, optionally filtered by category."""
    query = select(Template).order_by(Template.download_count.desc())
    if category:
        query = query.where(Template.category == category)
    result = await db.execute(query)
    return list(result.scalars().all())


@router.post("", response_model=TemplateResponse, status_code=201)
async def create_template(
    template_data: TemplateCreate, db: AsyncSession = Depends(get_db)
) -> Template:
    """Save the current agent as a template."""
    template = Template(
        name=template_data.name,
        description=template_data.description,
        graph_json=template_data.graph_json,
        category=template_data.category,
        author=template_data.author,
    )
    db.add(template)
    await db.flush()
    await db.refresh(template)
    return template


@router.get("/{template_id}", response_model=TemplateResponse)
async def get_template(template_id: str, db: AsyncSession = Depends(get_db)) -> Template:
    """Get a template by ID."""
    result = await db.execute(select(Template).where(Template.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    # Increment download count
    template.download_count += 1
    await db.flush()

    return template


@router.post("/{template_id}/import", response_model=AgentResponse, status_code=201)
async def import_template(template_id: str, db: AsyncSession = Depends(get_db)) -> Agent:
    """Import a template as a new agent."""
    result = await db.execute(select(Template).where(Template.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    agent = Agent(
        name=template.name,
        description=template.description,
        graph_json=template.graph_json,
        agent_type="text",  # Default, user can change later
    )
    db.add(agent)

    # Increment download count
    template.download_count += 1

    await db.flush()
    await db.refresh(agent)
    return agent


@router.delete("/{template_id}", status_code=204)
async def delete_template(template_id: str, db: AsyncSession = Depends(get_db)) -> None:
    """Delete a template by ID."""
    result = await db.execute(select(Template).where(Template.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    await db.delete(template)
