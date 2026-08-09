"""Tool node handler."""

from typing import Any

from app.engine.context import ExecutionContext
from app.engine.streaming import streaming_manager
from app.tools import get_tool


async def handle_tool(
    node_id: str,
    node_data: dict[str, Any],
    input_data: dict[str, Any],
    context: ExecutionContext,
) -> Any:
    """Execute a tool.

    Node data format:
        {
            "tool_name": "web_search",
            "config": {"max_results": 5}
        }

    Returns the tool output.
    """
    tool_name = node_data.get("tool_name", "")
    config = node_data.get("config", {})

    # Get the input for the tool
    tool_input = input_data.get("input") or input_data.get("output") or context.input_text

    # Get the tool function
    tool_fn = get_tool(tool_name)
    if not tool_fn:
        raise ValueError(f"Unknown tool: {tool_name}")

    # Send tool call event
    if context.ws:
        await streaming_manager.send_tool_call(
            context.ws, node_id, tool_name, {"input": str(tool_input), **config}
        )

    # Execute the tool
    result = await tool_fn(str(tool_input), config)

    # Send tool result event
    if context.ws:
        await streaming_manager.send_tool_result(context.ws, node_id, result)

    return result
