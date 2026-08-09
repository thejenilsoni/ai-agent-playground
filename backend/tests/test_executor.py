"""Exercises the DAG executor's core behavior via execute_graph (DB-free entry point).

Only reference/test app/engine/executor.py here - it is not modified by these
tests. A parallel workstream may change its timeout/retry behavior; these
tests are written against its current behavior only.
"""

import asyncio

import pytest

from app.engine.executor import execute_graph


async def test_linear_graph_executes_in_order_and_produces_final_output():
    graph = {
        "nodes": [
            {
                "id": "n1",
                "type": "prompt_template",
                "data": {"template": "Hello, {{input}}!", "variables": ["input"]},
            },
            {"id": "n2", "type": "output", "data": {"format": "plain"}},
        ],
        "edges": [{"source": "n1", "target": "n2"}],
    }
    result = await execute_graph(graph=graph, input_text="World", agent_id="agent-1")
    assert result == "Hello, World!"


async def test_empty_graph_returns_placeholder():
    result = await execute_graph(graph={"nodes": [], "edges": []}, input_text="x", agent_id="agent-empty")
    assert result == "[Empty graph - no nodes to execute]"


async def test_unhandled_node_type_does_not_crash_the_run():
    graph = {
        "nodes": [{"id": "n1", "type": "totally_unknown_type", "data": {}}],
        "edges": [],
    }
    # Should not raise - the executor logs an error event and moves on.
    result = await execute_graph(graph=graph, input_text="x", agent_id="agent-unknown")
    assert result == ""


class TestConditionBranching:
    """condition branching picks the right branch, and prunes the other."""

    @staticmethod
    def _graph():
        return {
            "nodes": [
                {
                    "id": "cond",
                    "type": "condition",
                    "data": {"field": "input", "operator": "contains", "value": "hello"},
                },
                {
                    "id": "true_node",
                    "type": "prompt_template",
                    "data": {"template": "WENT_TRUE", "variables": []},
                },
                {
                    "id": "false_node",
                    "type": "prompt_template",
                    "data": {"template": "WENT_FALSE", "variables": []},
                },
            ],
            "edges": [
                {"source": "cond", "target": "true_node", "sourceHandle": "true"},
                {"source": "cond", "target": "false_node", "sourceHandle": "false"},
            ],
        }

    async def test_true_branch_taken_when_condition_matches(self):
        result = await execute_graph(
            graph=self._graph(), input_text="hello world", agent_id="agent-cond-true"
        )
        assert result == "WENT_TRUE"

    async def test_false_branch_taken_when_condition_does_not_match(self):
        result = await execute_graph(
            graph=self._graph(), input_text="goodbye world", agent_id="agent-cond-false"
        )
        assert result == "WENT_FALSE"


async def test_cyclic_graph_terminates_instead_of_hanging():
    """A cycle (a -> b -> a) must not cause execute_graph to hang forever.

    The executor runs an upfront cycle check over the whole graph before
    executing anything. A cyclic graph is rejected immediately by raising
    ValueError - callers (the websocket handler, the REST run endpoint)
    already have a try/except around execute_graph that turns any raised
    exception into a status="failed" run with the error message persisted,
    so raising (rather than returning "" and relying on a best-effort
    streaming-only notification that's a no-op when ws=None) is what makes
    a cyclic graph actually surface as a failure through both the REST and
    websocket paths, not just a silently "completed" run with empty output.
    """
    graph = {
        "nodes": [
            {"id": "a", "type": "prompt_template", "data": {"template": "A_OUT", "variables": []}},
            {"id": "b", "type": "prompt_template", "data": {"template": "B_OUT", "variables": []}},
        ],
        "edges": [
            {"source": "a", "target": "b"},
            {"source": "b", "target": "a"},
        ],
    }
    with pytest.raises(ValueError, match="cycle"):
        await asyncio.wait_for(
            execute_graph(graph=graph, input_text="start", agent_id="agent-cycle"), timeout=5
        )


async def test_self_loop_node_terminates_instead_of_hanging():
    """A self-loop (a -> a) is also a cycle and must be rejected upfront."""
    graph = {
        "nodes": [
            {"id": "a", "type": "output", "data": {"format": "plain"}},
        ],
        "edges": [{"source": "a", "target": "a"}],
    }
    with pytest.raises(ValueError, match="cycle"):
        await asyncio.wait_for(
            execute_graph(graph=graph, input_text="loopy", agent_id="agent-self-loop"), timeout=5
        )


async def test_diamond_graph_executes_correctly_without_false_positive_cycle():
    """A -> B, A -> C, B -> D, C -> D is acyclic branching, not a cycle.

    D has two incoming edges from B and C (both reachable from A via two
    different paths) - this must not be mistaken for a cycle by the upfront
    DAG check, and D should only run once both B and C have completed.
    """
    graph = {
        "nodes": [
            {"id": "a", "type": "prompt_template", "data": {"template": "A", "variables": []}},
            {"id": "b", "type": "prompt_template", "data": {"template": "B", "variables": []}},
            {"id": "c", "type": "prompt_template", "data": {"template": "C", "variables": []}},
            {"id": "d", "type": "output", "data": {"format": "plain"}},
        ],
        "edges": [
            {"source": "a", "target": "b"},
            {"source": "a", "target": "c"},
            {"source": "b", "target": "d"},
            {"source": "c", "target": "d"},
        ],
    }
    result = await asyncio.wait_for(
        execute_graph(graph=graph, input_text="start", agent_id="agent-diamond"), timeout=5
    )
    # D only becomes ready once both B and C (its two upstream branches) have
    # completed - proving the diamond shape (two paths converging on one
    # node) is handled correctly and isn't mistaken for a cycle. D reads
    # whichever upstream value landed last under the "output" input key
    # (C, since c->d is processed after b->d) and passes it through as
    # plain-format output.
    assert result == "C"
