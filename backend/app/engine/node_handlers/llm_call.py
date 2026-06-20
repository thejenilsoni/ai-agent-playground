"""LLM Call node handler."""

from typing import Any

from app.engine.context import ExecutionContext
from app.engine.streaming import streaming_manager
from app.llm.provider import LLMProvider, Message


async def handle_llm_call(
    node_id: str,
    node_data: dict[str, Any],
    input_data: dict[str, Any],
    context: ExecutionContext,
) -> str:
    """Execute an LLM call.

    Node data format:
        {
            "provider": "openai",
            "model": "gpt-4o",
            "temperature": 0.7,
            "max_tokens": 2048,
            "system_prompt": "You are a helpful assistant."
        }

    Returns the LLM response text.
    """
    provider_name = node_data.get("provider", "openai")
    model = node_data.get("model", "gpt-4o")
    temperature = node_data.get("temperature", 0.7)
    max_tokens = node_data.get("max_tokens", 2048)
    system_prompt = node_data.get("system_prompt", "")

    # Build the full model string
    if "/" not in model:
        full_model = f"{provider_name}/{model}"
    else:
        full_model = model

    # Get the input text - from input handle or fall back to context input
    user_input = input_data.get("input") or input_data.get("output") or context.input_text

    # Build messages
    messages: list[Message] = []
    if system_prompt:
        messages.append(Message(role="system", content=system_prompt))
    messages.append(Message(role="user", content=str(user_input)))

    # Get or create LLM provider
    llm = context.llm_provider or LLMProvider(api_keys=context.api_keys)

    # Stream tokens if we have a WebSocket
    if context.ws:
        full_response = []
        async for token in llm.stream_complete(
            full_model,
            messages,
            temperature=temperature,
            max_tokens=max_tokens,
        ):
            full_response.append(token)
            await streaming_manager.send_token(context.ws, node_id, token)
            if context.cancelled:
                break
        result = "".join(full_response)
    else:
        # Non-streaming
        response = await llm.complete(
            full_model,
            messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        result = response.content
        context.total_tokens += response.tokens_used

    return result
