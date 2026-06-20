"""Built-in tools for the agent execution engine."""

from typing import Any, Callable, Awaitable

from app.tools.web_search import web_search
from app.tools.file_ops import file_read, file_write

ToolFunction = Callable[[str, dict[str, Any]], Awaitable[Any]]

TOOL_REGISTRY: dict[str, ToolFunction] = {
    "web_search": web_search,
    "file_read": file_read,
    "file_write": file_write,
}


def get_tool(tool_name: str) -> ToolFunction | None:
    """Get a tool by name."""
    return TOOL_REGISTRY.get(tool_name)


def list_tools() -> list[str]:
    """List all available tool names."""
    return list(TOOL_REGISTRY.keys())
