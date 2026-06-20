"""Node handlers for the agent execution engine."""

from typing import Any, Callable, Awaitable

from app.engine.node_handlers.condition import handle_condition
from app.engine.node_handlers.llm_call import handle_llm_call
from app.engine.node_handlers.output import handle_output
from app.engine.node_handlers.prompt_template import handle_prompt_template
from app.engine.node_handlers.rag_retriever import handle_rag_retriever
from app.engine.node_handlers.tool import handle_tool
from app.engine.node_handlers.multi_agent_router import handle_multi_agent_router

NodeHandler = Callable[..., Awaitable[Any]]

HANDLER_REGISTRY: dict[str, NodeHandler] = {
    "prompt_template": handle_prompt_template,
    "llm_call": handle_llm_call,
    "tool": handle_tool,
    "rag_retriever": handle_rag_retriever,
    "condition": handle_condition,
    "output": handle_output,
    "multi_agent_router": handle_multi_agent_router,
}


def get_handler(node_type: str) -> NodeHandler | None:
    """Get the handler for a specific node type."""
    return HANDLER_REGISTRY.get(node_type)
