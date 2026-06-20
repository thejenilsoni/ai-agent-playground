"""Condition node handler."""

from typing import Any

from app.engine.context import ExecutionContext
from app.engine.streaming import streaming_manager


async def handle_condition(
    node_id: str,
    node_data: dict[str, Any],
    input_data: dict[str, Any],
    context: ExecutionContext,
) -> dict[str, Any]:
    """Evaluate a condition and return which branch to take.

    Node data format:
        {
            "field": "input",
            "operator": "contains",
            "value": "hello"
        }

    Returns a dict with 'branch' (true/false) and 'value' (the passed-through input).
    """
    field_name = node_data.get("field", "input")
    operator = node_data.get("operator", "eq")
    compare_value = node_data.get("value", "")

    # Get the value to evaluate
    if field_name == "input":
        actual_value = input_data.get("input") or input_data.get("output") or context.input_text
    else:
        actual_value = input_data.get(field_name, "")

    # Evaluate the condition
    result = _evaluate_condition(str(actual_value), operator, str(compare_value))

    branch = "true" if result else "false"

    # Send condition event
    if context.ws:
        await streaming_manager.send_condition(context.ws, node_id, branch)

    # Return both the branch decision and the input value for pass-through
    return {"branch": branch, "value": actual_value}


def _evaluate_condition(actual: str, operator: str, expected: str) -> bool:
    """Evaluate a comparison operation."""
    match operator:
        case "eq":
            return actual == expected
        case "neq":
            return actual != expected
        case "contains":
            return expected.lower() in actual.lower()
        case "not_contains":
            return expected.lower() not in actual.lower()
        case "starts_with":
            return actual.lower().startswith(expected.lower())
        case "ends_with":
            return actual.lower().endswith(expected.lower())
        case "gt":
            try:
                return float(actual) > float(expected)
            except ValueError:
                return len(actual) > len(expected)
        case "lt":
            try:
                return float(actual) < float(expected)
            except ValueError:
                return len(actual) < len(expected)
        case "is_empty":
            return not actual.strip()
        case "is_not_empty":
            return bool(actual.strip())
        case _:
            return False
