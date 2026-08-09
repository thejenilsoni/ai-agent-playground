"""AI Agent Playground - Backend API."""

import os
import time
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.api.routes import agents, knowledge_bases, providers, runs, templates
from app.config import settings
from app.database import Base, async_session_factory, engine
from app.engine.executor import execute_graph
from app.models.agent import Agent
from app.models.run import Run


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan handler - creates tables on startup."""
    # Create upload directory
    os.makedirs(settings.upload_dir, exist_ok=True)

    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield


app = FastAPI(
    title="AI Agent Playground",
    description="Backend API for the AI Agent Playground - build, test, and compare AI agents visually",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(agents.router)
app.include_router(runs.router)
app.include_router(templates.router)
app.include_router(knowledge_bases.router)
app.include_router(providers.router)


@app.get("/api/health", tags=["health"])
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy", "service": "ai-agent-playground"}


@app.websocket("/ws/runs/stream")
async def websocket_run_stream(websocket: WebSocket) -> None:
    """WebSocket endpoint for streaming agent execution."""
    await websocket.accept()

    try:
        while True:
            # Receive start_run or cancel_run message
            data = await websocket.receive_json()
            msg_type = data.get("type")

            if msg_type == "start_run":
                agent_id = data.get("agent_id", "")
                input_text = data.get("input", "")
                api_keys = data.get("api_keys", {})

                # Load agent
                async with async_session_factory() as session:
                    result = await session.execute(
                        select(Agent).where(Agent.id == agent_id)
                    )
                    agent = result.scalar_one_or_none()

                    if not agent:
                        await websocket.send_json(
                            {"type": "error", "node_id": None, "message": "Agent not found"}
                        )
                        continue

                    # Create run record
                    run_id = str(__import__("uuid").uuid4())
                    run = Run(
                        id=run_id,
                        agent_id=agent_id,
                        status="running",
                        input_text=input_text,
                    )
                    session.add(run)
                    await session.commit()

                # Execute the graph with streaming
                start_time = time.time()
                trace_steps: list[dict[str, Any]] = []
                try:
                    output = await execute_graph(
                        graph=agent.graph_json,
                        input_text=input_text,
                        agent_id=agent_id,
                        api_keys=api_keys,
                        ws=websocket,
                        trace_out=trace_steps,
                        run_id=run_id,
                    )
                    status = "completed"
                    error_msg = None
                except Exception as e:
                    output = ""
                    status = "failed"
                    error_msg = str(e)
                    await websocket.send_json(
                        {"type": "error", "node_id": None, "message": error_msg}
                    )

                latency_ms = int((time.time() - start_time) * 1000)

                # Update run record
                async with async_session_factory() as session:
                    result = await session.execute(
                        select(Run).where(Run.id == run_id)
                    )
                    run = result.scalar_one_or_none()
                    if run:
                        run.status = status
                        run.output_text = output
                        run.trace_json = trace_steps
                        run.latency_ms = latency_ms
                        run.error_message = error_msg
                        await session.commit()

            elif msg_type == "cancel_run":
                # Cancel is handled by context.cancelled flag in executor
                # For now, we just close the connection
                break

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_json(
                {"type": "error", "node_id": None, "message": str(e)}
            )
        except Exception:
            pass
