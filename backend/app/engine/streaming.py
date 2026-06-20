"""WebSocket streaming manager for real-time execution updates."""

from typing import Any

from fastapi import WebSocket


class StreamingManager:
    """Manages WebSocket connections and broadcasts execution events."""

    async def send_event(self, ws: WebSocket | None, event: dict[str, Any]) -> None:
        """Send a streaming event to the connected client."""
        if ws is None:
            return
        try:
            await ws.send_json(event)
        except Exception:
            pass  # Connection may have been closed

    async def send_run_started(self, ws: WebSocket | None, run_id: str) -> None:
        await self.send_event(ws, {"type": "run_started", "run_id": run_id})

    async def send_node_start(
        self, ws: WebSocket | None, node_id: str, node_type: str, step: int
    ) -> None:
        await self.send_event(
            ws,
            {"type": "node_start", "node_id": node_id, "node_type": node_type, "step": step},
        )

    async def send_token(self, ws: WebSocket | None, node_id: str, delta: str) -> None:
        await self.send_event(ws, {"type": "token", "node_id": node_id, "delta": delta})

    async def send_tool_call(
        self, ws: WebSocket | None, node_id: str, tool: str, args: dict[str, Any]
    ) -> None:
        await self.send_event(
            ws,
            {"type": "tool_call", "node_id": node_id, "tool": tool, "args": args},
        )

    async def send_tool_result(
        self, ws: WebSocket | None, node_id: str, result: Any
    ) -> None:
        await self.send_event(
            ws, {"type": "tool_result", "node_id": node_id, "result": result}
        )

    async def send_node_complete(
        self, ws: WebSocket | None, node_id: str, output: Any
    ) -> None:
        await self.send_event(
            ws, {"type": "node_complete", "node_id": node_id, "output": output}
        )

    async def send_condition(
        self, ws: WebSocket | None, node_id: str, branch: str
    ) -> None:
        await self.send_event(
            ws, {"type": "condition", "node_id": node_id, "branch": branch}
        )

    async def send_error(
        self, ws: WebSocket | None, node_id: str | None, message: str
    ) -> None:
        await self.send_event(
            ws, {"type": "error", "node_id": node_id, "message": message}
        )

    async def send_run_complete(
        self,
        ws: WebSocket | None,
        run_id: str,
        final_output: str,
        trace: list[dict[str, Any]],
    ) -> None:
        await self.send_event(
            ws,
            {
                "type": "run_complete",
                "run_id": run_id,
                "final_output": final_output,
                "trace": trace,
            },
        )


# Singleton instance
streaming_manager = StreamingManager()
