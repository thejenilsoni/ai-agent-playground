"""LLM Call node handler."""

import asyncio
import random
from typing import Any

from app.engine.context import ExecutionContext
from app.engine.streaming import streaming_manager
from app.llm.provider import LLMCallError, LLMProvider, Message

# Default number of retries on transient/retryable LLM errors (rate limits,
# network errors, upstream 5xxs). Overridable per-node via
# node_data["max_retries"]. 1 retry means the call is attempted up to twice.
DEFAULT_MAX_RETRIES = 1

# Backoff base, in seconds - grows exponentially with each retry attempt
# (0.5s, 1s, 2s, ...) plus a small jitter to avoid thundering-herd retries.
RETRY_BACKOFF_BASE_SECONDS = 0.5


def _is_retryable(exc: Exception) -> bool:
    """Whether the exception represents a transient failure worth retrying."""
    return isinstance(exc, LLMCallError) and exc.retryable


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
            "system_prompt": "You are a helpful assistant.",
            "max_retries": 1
        }

    On transient/retryable errors (rate limits, network errors, upstream
    5xxs) the call is retried with a short exponential backoff, up to
    `max_retries` times. Non-retryable errors (bad request, auth, content
    policy, etc.) are raised immediately without retrying.

    Returns the LLM response text.
    """
    provider_name = node_data.get("provider", "openai")
    model = node_data.get("model", "gpt-4o")
    temperature = node_data.get("temperature", 0.7)
    max_tokens = node_data.get("max_tokens", 2048)
    system_prompt = node_data.get("system_prompt", "")

    try:
        max_retries = max(0, int(node_data.get("max_retries", DEFAULT_MAX_RETRIES)))
    except (TypeError, ValueError):
        max_retries = DEFAULT_MAX_RETRIES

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

    attempt = 0
    while True:
        try:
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

        except Exception as e:
            if attempt < max_retries and _is_retryable(e):
                backoff = RETRY_BACKOFF_BASE_SECONDS * (2**attempt) + random.uniform(0, 0.1)
                attempt += 1
                await asyncio.sleep(backoff)
                continue
            raise
