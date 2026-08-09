"""Multi-Agent Router node handler."""

import asyncio
from typing import Any

from app.engine.context import ExecutionContext


async def handle_multi_agent_router(
    node_id: str,
    node_data: dict[str, Any],
    input_data: dict[str, Any],
    context: ExecutionContext,
) -> str:
    """Route input to multiple agents and aggregate results.

    Node data format:
        {
            "strategy": "sequential" | "parallel" | "delegate",
            "agent_ids": ["uuid1", "uuid2", ...]
        }

    Strategies:
        - sequential: Run agents one after another, chaining outputs
        - parallel: Run all agents simultaneously, aggregate results
        - delegate: Use LLM to decide which agent handles the task

    Returns the aggregated output.
    """
    strategy = node_data.get("strategy", "sequential")
    agent_ids = node_data.get("agent_ids", [])

    if not agent_ids:
        return "[No agents configured in router]"

    # Get the input
    task_input = input_data.get("input") or input_data.get("output") or context.input_text

    match strategy:
        case "sequential":
            return await _run_sequential(agent_ids, str(task_input), context)
        case "parallel":
            return await _run_parallel(agent_ids, str(task_input), context)
        case "delegate":
            return await _run_delegate(agent_ids, str(task_input), context)
        case _:
            return f"[Unknown strategy: {strategy}]"


async def _run_sequential(agent_ids: list[str], input_text: str, context: ExecutionContext) -> str:
    """Run agents sequentially, chaining outputs."""
    from app.engine.executor import execute_agent

    current_input = input_text
    results = []

    for agent_id in agent_ids:
        if context.cancelled:
            break
        result = await execute_agent(agent_id, current_input, context.api_keys, context.ws)
        results.append(result)
        current_input = result  # Chain output to next agent's input

    return results[-1] if results else ""


async def _run_parallel(agent_ids: list[str], input_text: str, context: ExecutionContext) -> str:
    """Run agents in parallel and aggregate results."""
    from app.engine.executor import execute_agent

    tasks = [
        execute_agent(agent_id, input_text, context.api_keys, context.ws) for agent_id in agent_ids
    ]

    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Format results
    output_parts = []
    for i, (agent_id, result) in enumerate(zip(agent_ids, results), 1):
        if isinstance(result, Exception):
            output_parts.append(f"[Agent {i} ({agent_id[:8]}) failed: {result}]")
        else:
            output_parts.append(f"[Agent {i} ({agent_id[:8]})]\n{result}")

    return "\n\n---\n\n".join(output_parts)


async def _run_delegate(agent_ids: list[str], input_text: str, context: ExecutionContext) -> str:
    """Use LLM to decide which agent handles the task."""
    from app.engine.executor import execute_agent
    from app.llm.provider import LLMProvider, Message

    llm = context.llm_provider or LLMProvider(api_keys=context.api_keys)

    # Build a prompt asking the LLM to choose an agent
    agent_list = "\n".join(f"{i + 1}. Agent {agent_id[:8]}" for i, agent_id in enumerate(agent_ids))

    messages = [
        Message(
            role="system",
            content=f"You are a task router. Given the following agents:\n{agent_list}\n\n"
            f"Choose the best agent for the task. "
            f"Respond ONLY with the number (1-{len(agent_ids)}).",
        ),
        Message(role="user", content=input_text),
    ]

    try:
        response = await llm.complete("openai/gpt-4o-mini", messages, temperature=0)
        # Parse the response to get the agent index
        choice = response.content.strip()
        idx = int(choice) - 1
        if 0 <= idx < len(agent_ids):
            selected_agent = agent_ids[idx]
        else:
            selected_agent = agent_ids[0]
    except (ValueError, IndexError):
        selected_agent = agent_ids[0]

    return await execute_agent(selected_agent, input_text, context.api_keys, context.ws)
