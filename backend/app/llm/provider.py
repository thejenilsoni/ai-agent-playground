"""LLM Provider - unified wrapper around litellm for multi-provider support."""

from typing import Any, AsyncGenerator

import litellm
from pydantic import BaseModel


class Message(BaseModel):
    """A chat message."""

    role: str  # system, user, assistant
    content: str


class ToolCall(BaseModel):
    """A tool call from the model."""

    id: str
    name: str
    arguments: dict[str, Any]


class CompletionResult(BaseModel):
    """Result from a completion call."""

    content: str
    tool_calls: list[ToolCall] | None = None
    tokens_used: int = 0
    model: str = ""
    provider: str = ""


class LLMCallError(ValueError):
    """Raised when an LLM call fails.

    `retryable` flags whether the underlying failure is transient (network
    errors, rate limits, timeouts, upstream 5xxs) as opposed to a
    non-retryable failure (bad request, auth, content policy, etc.) so
    callers can decide whether to retry. Subclasses ValueError to stay
    backward compatible with any existing `except ValueError` handling.
    """

    def __init__(self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


# litellm exception types that represent transient/retryable failures
# (network issues, rate limiting, timeouts, a service explicitly signaling
# it's temporarily unavailable via a 503). Deliberately NOT included:
# litellm.exceptions.InternalServerError - empirically, some providers'
# litellm integrations raise this for local/deterministic problems (e.g.
# missing credentials) rather than genuine upstream 5xxs, so treating it as
# retryable risks silently retrying (and delaying) a failure that will
# never succeed. Being conservative here is safer than retrying blindly.
_RETRYABLE_LITELLM_EXCEPTIONS = (
    litellm.exceptions.RateLimitError,
    litellm.exceptions.APIConnectionError,  # also covers litellm.exceptions.Timeout
    litellm.exceptions.ServiceUnavailableError,
)

# litellm exception types that should never be retried (the request itself
# is invalid, or credentials/permissions are the problem).
_NON_RETRYABLE_LITELLM_EXCEPTIONS = (
    litellm.exceptions.AuthenticationError,
    litellm.exceptions.PermissionDeniedError,
    litellm.exceptions.BadRequestError,  # also covers ContentPolicyViolationError, ContextWindowExceededError, etc.
    litellm.exceptions.NotFoundError,
    litellm.exceptions.InternalServerError,
)


def _wrap_litellm_error(e: Exception, model: str, action: str) -> LLMCallError:
    """Translate a litellm exception into an LLMCallError with retryability info."""
    if isinstance(e, _NON_RETRYABLE_LITELLM_EXCEPTIONS):
        return LLMCallError(f"{action} failed for {model}: {e}", retryable=False)
    if isinstance(e, _RETRYABLE_LITELLM_EXCEPTIONS):
        return LLMCallError(f"{action} failed for {model}: {e}", retryable=True)
    # Unknown/unclassified error - be conservative and don't retry.
    return LLMCallError(f"{action} failed for {model}: {e}", retryable=False)


class LLMProvider:
    """Unified LLM provider using litellm for multi-provider support.

    Model strings encode the provider:
        - "openai/gpt-4o"
        - "anthropic/claude-sonnet-4-20250514"
        - "gemini/gemini-2.0-flash"
        - "ollama/llama3.1"
    """

    def __init__(self, api_keys: dict[str, str] | None = None):
        self.api_keys = api_keys or {}

    def _get_api_key(self, model: str) -> str | None:
        """Extract the API key for the given model based on provider."""
        provider = model.split("/")[0] if "/" in model else "openai"
        return self.api_keys.get(provider)

    def _get_api_base(self, model: str) -> str | None:
        """Get the API base URL if needed (for Ollama)."""
        if model.startswith("ollama/"):
            from app.config import settings

            return settings.ollama_base_url
        return None

    async def complete(
        self,
        model: str,
        messages: list[Message],
        *,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        tools: list[dict[str, Any]] | None = None,
        stream: bool = False,
    ) -> CompletionResult:
        """Get a completion from the specified model."""
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }

        # Add API key if available
        api_key = self._get_api_key(model)
        if api_key:
            kwargs["api_key"] = api_key

        # Add API base for Ollama
        api_base = self._get_api_base(model)
        if api_base:
            kwargs["api_base"] = api_base

        # Add tools if provided
        if tools:
            kwargs["tools"] = tools

        try:
            response = await litellm.acompletion(**kwargs)

            if stream:
                # For streaming, we return a generator
                return self._handle_stream_response(response, model)

            # Handle regular response
            choice = response.choices[0]
            content = choice.message.content or ""
            tool_calls = None

            if choice.message.tool_calls:
                tool_calls = [
                    ToolCall(
                        id=tc.id,
                        name=tc.function.name,
                        arguments=litellm.json.loads(tc.function.arguments)
                        if isinstance(tc.function.arguments, str)
                        else tc.function.arguments,
                    )
                    for tc in choice.message.tool_calls
                ]

            return CompletionResult(
                content=content,
                tool_calls=tool_calls,
                tokens_used=response.usage.total_tokens if response.usage else 0,
                model=response.model or model,
                provider=model.split("/")[0] if "/" in model else "openai",
            )

        except litellm.exceptions.AuthenticationError as e:
            raise LLMCallError(f"Authentication failed for {model}: {e}", retryable=False) from e
        except litellm.exceptions.RateLimitError as e:
            raise LLMCallError(f"Rate limit exceeded for {model}: {e}", retryable=True) from e
        except (
            litellm.exceptions.PermissionDeniedError,
            litellm.exceptions.BadRequestError,
            litellm.exceptions.NotFoundError,
            litellm.exceptions.APIConnectionError,
            litellm.exceptions.ServiceUnavailableError,
            litellm.exceptions.InternalServerError,
        ) as e:
            raise _wrap_litellm_error(e, model, "LLM call") from e
        except Exception as e:
            raise LLMCallError(f"LLM call failed for {model}: {e}", retryable=False) from e

    async def stream_complete(
        self,
        model: str,
        messages: list[Message],
        *,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        tools: list[dict[str, Any]] | None = None,
    ) -> AsyncGenerator[str, None]:
        """Stream tokens from the specified model."""
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }

        api_key = self._get_api_key(model)
        if api_key:
            kwargs["api_key"] = api_key

        api_base = self._get_api_base(model)
        if api_base:
            kwargs["api_base"] = api_base

        if tools:
            kwargs["tools"] = tools

        try:
            response = await litellm.acompletion(**kwargs)
            async for chunk in response:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except (
            litellm.exceptions.AuthenticationError,
            litellm.exceptions.RateLimitError,
            litellm.exceptions.PermissionDeniedError,
            litellm.exceptions.BadRequestError,
            litellm.exceptions.NotFoundError,
            litellm.exceptions.APIConnectionError,
            litellm.exceptions.ServiceUnavailableError,
            litellm.exceptions.InternalServerError,
        ) as e:
            raise _wrap_litellm_error(e, model, "Streaming") from e
        except Exception as e:
            raise LLMCallError(f"Streaming failed for {model}: {e}", retryable=False) from e

    async def _handle_stream_response(
        self, response: Any, model: str
    ) -> CompletionResult:
        """Handle streaming response and aggregate into a single result."""
        content_parts = []
        async for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                content_parts.append(chunk.choices[0].delta.content)

        return CompletionResult(
            content="".join(content_parts),
            tokens_used=0,  # Streaming doesn't always give token counts
            model=model,
            provider=model.split("/")[0] if "/" in model else "openai",
        )


# Singleton instance
provider = LLMProvider()
