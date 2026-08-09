"""Prompt Template node handler."""

from typing import Any

from app.engine.context import ExecutionContext


async def handle_prompt_template(
    node_id: str,
    node_data: dict[str, Any],
    input_data: dict[str, Any],
    context: ExecutionContext,
) -> str:
    """Render a prompt template with variables.

    Node data format:
        {
            "template": "Research the following: {{input}}",
            "variables": ["input"]
        }

    Returns the rendered template string.
    """
    template: str = node_data.get("template", "{{input}}")
    variables: list[str] = node_data.get("variables", ["input"])

    # Build the variable mapping
    var_values: dict[str, str] = {}

    # The user input is always available as 'input'
    var_values["input"] = context.input_text

    # Also use any input data from upstream nodes
    if input_data:
        for key, value in input_data.items():
            if isinstance(value, str):
                var_values[key] = value

    # Simple template substitution: replace {{var}} with value
    result = template
    for var_name in variables:
        placeholder = "{{" + var_name + "}}"
        value = var_values.get(var_name, "")
        result = result.replace(placeholder, str(value))

    return result
