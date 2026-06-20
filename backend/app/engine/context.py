"""Execution context - state bag passed through the graph during execution."""

from dataclasses import dataclass, field
from typing import Any

from fastapi import WebSocket

from app.llm.provider import LLMProvider


@dataclass
class TraceStep:
    """A single step in the execution trace."""

    node_id: str
    node_type: str
    step: int
    status: str  # started, completed, error
    input_data: Any | None = None
    output_data: Any | None = None
    error: str | None = None
    duration_ms: int | None = None


@dataclass
class ExecutionContext:
    """Context passed through the execution of an agent graph."""

    run_id: str
    agent_id: str
    input_text: str
    api_keys: dict[str, str] = field(default_factory=dict)
    node_outputs: dict[str, Any] = field(default_factory=dict)
    trace: list[TraceStep] = field(default_factory=list)
    ws: WebSocket | None = None
    cancelled: bool = False
    llm_provider: LLMProvider | None = None
    total_tokens: int = 0
    step_counter: int = 0

    def __post_init__(self) -> None:
        if self.llm_provider is None:
            self.llm_provider = LLMProvider(api_keys=self.api_keys)

    def next_step(self) -> int:
        """Get the next step number."""
        self.step_counter += 1
        return self.step_counter

    def add_trace(self, step: TraceStep) -> None:
        """Add a trace step to the execution trace."""
        self.trace.append(step)

    def set_node_output(self, node_id: str, output: Any) -> None:
        """Store the output of a node for downstream nodes to use."""
        self.node_outputs[node_id] = output

    def get_node_output(self, node_id: str) -> Any:
        """Retrieve the output of a previously executed node."""
        return self.node_outputs.get(node_id)

    def get_trace_dicts(self) -> list[dict[str, Any]]:
        """Convert trace steps to dictionaries for storage."""
        return [
            {
                "node_id": step.node_id,
                "node_type": step.node_type,
                "step": step.step,
                "status": step.status,
                "input_data": step.input_data,
                "output_data": step.output_data,
                "error": step.error,
                "duration_ms": step.duration_ms,
            }
            for step in self.trace
        ]
