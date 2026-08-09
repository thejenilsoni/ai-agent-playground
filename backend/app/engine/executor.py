"""DAG Executor - topological execution of agent graphs."""

import asyncio
import time
import uuid
from collections import defaultdict
from typing import Any

from fastapi import WebSocket
from sqlalchemy import select

from app.database import async_session_factory
from app.engine.context import ExecutionContext, TraceStep
from app.engine.node_handlers import get_handler
from app.engine.streaming import streaming_manager
from app.models.agent import Agent

# Maximum iterations per node to prevent infinite loops
MAX_ITERATIONS = 10

# Default per-node execution timeout, in seconds. Individual nodes can
# override this via node_data["timeout_seconds"].
DEFAULT_NODE_TIMEOUT_SECONDS = 60


async def execute_agent(
    agent_id: str,
    input_text: str,
    api_keys: dict[str, str] | None = None,
    ws: WebSocket | None = None,
) -> str:
    """Execute an agent by its ID.

    This is the main entry point for agent execution.
    Returns the final output text.
    """
    # Load agent from database
    async with async_session_factory() as session:
        result = await session.execute(select(Agent).where(Agent.id == agent_id))
        agent = result.scalar_one_or_none()
        if not agent:
            raise ValueError(f"Agent not found: {agent_id}")

        graph = agent.graph_json
        return await execute_graph(
            graph=graph,
            input_text=input_text,
            agent_id=agent_id,
            api_keys=api_keys or {},
            ws=ws,
        )


async def execute_graph(
    graph: dict[str, Any],
    input_text: str,
    agent_id: str,
    api_keys: dict[str, str] | None = None,
    ws: WebSocket | None = None,
    trace_out: list[dict[str, Any]] | None = None,
    run_id: str | None = None,
) -> str:
    """Execute a graph definition.

    Performs topological execution of the DAG, handling:
    - Node execution order based on dependencies
    - Condition branching
    - Cycle detection with max-iteration guard
    - Per-node timeouts (so a hanging node can't block the whole run)
    - Streaming events via WebSocket

    If `trace_out` is provided, the per-node trace steps (the same data
    returned by `context.get_trace_dicts()`) are appended to it once the
    run finishes, so callers can persist the full trace even though the
    return value here is just the final output text.

    `run_id` lets a caller that has already created the persisted Run row
    (e.g. the websocket handler) pass that same id through, so the
    run_started/run_complete events streamed to the client reference the
    same id the run is stored under - otherwise the id a client learns of
    live could never be used to fetch that run's history afterward. If
    omitted, a fresh id is generated (matching the previous behavior).
    """
    run_id = run_id or str(uuid.uuid4())
    nodes = graph.get("nodes", [])
    edges = graph.get("edges", [])

    if not nodes:
        return "[Empty graph - no nodes to execute]"

    # Create execution context
    context = ExecutionContext(
        run_id=run_id,
        agent_id=agent_id,
        input_text=input_text,
        api_keys=api_keys or {},
        ws=ws,
    )

    # Build node lookup
    node_map: dict[str, dict[str, Any]] = {n["id"]: n for n in nodes}

    # Build adjacency lists
    incoming: dict[str, list[dict[str, Any]]] = defaultdict(list)  # node_id -> incoming edges
    outgoing: dict[str, list[dict[str, Any]]] = defaultdict(list)  # node_id -> outgoing edges

    for edge in edges:
        incoming[edge["target"]].append(edge)
        outgoing[edge["source"]].append(edge)

    # Track execution counts for cycle detection
    exec_counts: dict[str, int] = defaultdict(int)

    # Track which nodes have been completed
    completed: set[str] = set()

    # Track which branches are pruned (for condition nodes)
    pruned: set[str] = set()

    # Send run started event
    await streaming_manager.send_run_started(ws, run_id)

    # Find starting nodes (nodes with no incoming edges)
    start_nodes = [n["id"] for n in nodes if not incoming[n["id"]]]
    if not start_nodes:
        # If no clear start, use first node
        start_nodes = [nodes[0]["id"]]

    # Execution queue
    ready_queue: list[str] = list(start_nodes)
    final_output = ""

    while ready_queue and not context.cancelled:
        node_id = ready_queue.pop(0)

        # Skip if already completed or pruned
        if node_id in completed or node_id in pruned:
            continue

        node = node_map.get(node_id)

        # Check max iterations - this guards against cycles in the graph
        # (a node that keeps getting re-queued, e.g. via a condition loop
        # feeding back into itself, would otherwise run forever).
        exec_counts[node_id] += 1
        if exec_counts[node_id] > MAX_ITERATIONS:
            error_msg = (
                f"Max iterations ({MAX_ITERATIONS}) exceeded for node '{node_id}' "
                "- likely a cycle in the graph"
            )
            step_num = context.next_step()
            trace_step = TraceStep(
                node_id=node_id,
                node_type=node.get("type", "") if node else "",
                step=step_num,
                status="error",
                error=error_msg,
            )
            context.add_trace(trace_step)
            await streaming_manager.send_error(ws, node_id, error_msg)
            continue

        if not node:
            continue

        node_type = node.get("type", "")
        node_data = node.get("data", {})

        # Gather input data from upstream nodes
        input_data: dict[str, Any] = {}
        for edge in incoming[node_id]:
            source_id = edge["source"]
            source_handle = edge.get("sourceHandle", "output")
            if source_id in context.node_outputs:
                output = context.node_outputs[source_id]
                if isinstance(output, dict) and "branch" in output:
                    # Condition node output - use the value
                    input_data[source_handle or "input"] = output.get("value", "")
                else:
                    input_data[source_handle or "input"] = output

        # Execute the node
        step_num = context.next_step()
        start_time = time.time()

        trace_step = TraceStep(
            node_id=node_id,
            node_type=node_type,
            step=step_num,
            status="started",
            input_data={k: str(v)[:500] for k, v in input_data.items()},
        )

        await streaming_manager.send_node_start(ws, node_id, node_type, step_num)

        handler = get_handler(node_type)
        if not handler:
            error_msg = f"No handler for node type: {node_type}"
            trace_step.status = "error"
            trace_step.error = error_msg
            context.add_trace(trace_step)
            await streaming_manager.send_error(ws, node_id, error_msg)
            continue

        raw_timeout = node_data.get("timeout_seconds")
        timeout_seconds = DEFAULT_NODE_TIMEOUT_SECONDS if raw_timeout is None else raw_timeout
        try:
            timeout_seconds = float(timeout_seconds)
            if timeout_seconds <= 0:
                timeout_seconds = DEFAULT_NODE_TIMEOUT_SECONDS
        except (TypeError, ValueError):
            timeout_seconds = DEFAULT_NODE_TIMEOUT_SECONDS

        try:
            output = await asyncio.wait_for(
                handler(node_id, node_data, input_data, context),
                timeout=timeout_seconds,
            )
            duration_ms = int((time.time() - start_time) * 1000)

            # Store output
            context.set_node_output(node_id, output)
            completed.add(node_id)

            # Update trace
            trace_step.status = "completed"
            trace_step.output_data = str(output)[:1000] if output else None
            trace_step.duration_ms = duration_ms
            context.add_trace(trace_step)

            # Send completion event
            await streaming_manager.send_node_complete(
                ws, node_id, str(output)[:500] if output else ""
            )

            # Track final output (from output nodes or last node)
            if node_type == "output" or not outgoing[node_id]:
                final_output = str(output) if output else ""

            # Handle condition branching - prune the non-selected branch
            if node_type == "condition" and isinstance(output, dict):
                branch = output.get("branch", "true")
                for edge in outgoing[node_id]:
                    edge_handle = edge.get("sourceHandle", "")
                    if edge_handle != branch:
                        # Prune this branch's downstream
                        _prune_branch(edge["target"], outgoing, pruned)

            # Add downstream nodes to ready queue
            for edge in outgoing[node_id]:
                target_id = edge["target"]
                if target_id not in completed and target_id not in pruned:
                    # Check if all required inputs are ready
                    all_inputs_ready = all(
                        e["source"] in completed
                        for e in incoming[target_id]
                        if e["source"] not in pruned
                    )
                    if all_inputs_ready and target_id not in ready_queue:
                        ready_queue.append(target_id)

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            if isinstance(e, asyncio.TimeoutError):
                error_msg = f"Node timed out after {timeout_seconds:g}s"
            else:
                error_msg = str(e)

            trace_step.status = "error"
            trace_step.error = error_msg
            trace_step.duration_ms = duration_ms
            context.add_trace(trace_step)

            await streaming_manager.send_error(ws, node_id, error_msg)

            # Mark as completed to unblock downstream (they'll get empty input)
            completed.add(node_id)
            context.set_node_output(node_id, f"[Error: {error_msg}]")

            # Still add downstream to queue
            for edge in outgoing[node_id]:
                target_id = edge["target"]
                if target_id not in completed and target_id not in ready_queue:
                    ready_queue.append(target_id)

    # Send run complete event
    trace_dicts = context.get_trace_dicts()
    await streaming_manager.send_run_complete(ws, run_id, final_output, trace_dicts)

    if trace_out is not None:
        trace_out.extend(trace_dicts)

    return final_output


def _prune_branch(
    node_id: str, outgoing: dict[str, list[dict[str, Any]]], pruned: set[str]
) -> None:
    """Recursively mark all downstream nodes as pruned."""
    if node_id in pruned:
        return
    pruned.add(node_id)
    for edge in outgoing.get(node_id, []):
        _prune_branch(edge["target"], outgoing, pruned)
