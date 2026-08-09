"""Run routes (REST + WebSocket endpoints)."""

import asyncio
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.engine.executor import execute_graph
from app.models.agent import Agent
from app.models.run import Run
from app.schemas.run import RunCreate, RunResponse

router = APIRouter(prefix="/api/runs", tags=["runs"])


@router.get("/{run_id}", response_model=RunResponse)
async def get_run(run_id: str, db: AsyncSession = Depends(get_db)) -> Run:
    """Get a run by ID."""
    result = await db.execute(select(Run).where(Run.id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.get("/{run_id}/trace", response_model=list[dict])
async def get_run_trace(run_id: str, db: AsyncSession = Depends(get_db)) -> list[dict]:
    """Get detailed step-by-step trace for a run."""
    result = await db.execute(select(Run).where(Run.id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run.trace_json or []


@router.get("", response_model=list[RunResponse])
async def list_runs(
    agent_id: str | None = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
) -> list[Run]:
    """List runs, optionally filtered by agent_id."""
    query = select(Run).order_by(Run.created_at.desc()).limit(limit)
    if agent_id:
        query = query.where(Run.agent_id == agent_id)
    result = await db.execute(query)
    return list(result.scalars().all())


@router.post("", response_model=RunResponse, status_code=201)
async def create_run(run_data: RunCreate, db: AsyncSession = Depends(get_db)) -> Run:
    """Start a new run (non-streaming). For streaming, use the WebSocket endpoint."""
    # Load the agent
    result = await db.execute(select(Agent).where(Agent.id == run_data.agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    # Execute the agent
    import time
    start_time = time.time()

    trace_steps: list[dict[str, Any]] = []
    try:
        output = await execute_graph(
            graph=agent.graph_json,
            input_text=run_data.input_text,
            agent_id=agent.id,
            api_keys=run_data.api_keys,
            ws=None,  # Non-streaming
            trace_out=trace_steps,
        )
        status = "completed"
        error_msg = None
    except Exception as e:
        output = ""
        status = "failed"
        error_msg = str(e)

    latency_ms = int((time.time() - start_time) * 1000)

    # Save the run
    run = Run(
        agent_id=run_data.agent_id,
        status=status,
        input_text=run_data.input_text,
        output_text=output,
        trace_json=trace_steps,
        latency_ms=latency_ms,
        error_message=error_msg,
    )
    db.add(run)
    await db.flush()
    await db.refresh(run)
    return run
