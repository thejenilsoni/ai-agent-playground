"""Output node handler."""

from typing import Any

from app.engine.context import ExecutionContext


async def handle_output(
    node_id: str,
    node_data: dict[str, Any],
    input_data: dict[str, Any],
    context: ExecutionContext,
) -> str:
    """Format and return the final output.

    Node data format:
        {
            "format": "markdown" | "plain" | "json"
        }

    Returns the formatted output string.
    """
    output_format = node_data.get("format", "markdown")

    # Get the input - could be from multiple sources
    output = input_data.get("input") or input_data.get("output") or context.input_text

    # Convert to string if needed
    if not isinstance(output, str):
        output = str(output)

    # Apply formatting based on output format
    match output_format:
        case "markdown":
            return output
        case "plain":
            # Strip markdown formatting
            import re

            output = re.sub(r"\*\*([^*]+)\*\*", r"\1", output)
            output = re.sub(r"\*([^*]+)\*", r"\1", output)
            output = re.sub(r"#{1,6}\s+", "", output)
            output = re.sub(r"```[\s\S]*?```", "", output)
            return output
        case "json":
            # Try to parse as JSON, if not valid, wrap in JSON
            import json

            try:
                json.loads(output)
                return output
            except json.JSONDecodeError:
                return json.dumps({"output": output}, indent=2)
        case _:
            return output
