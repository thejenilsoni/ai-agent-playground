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

    Under the executor's current queueing rules, a node is only re-eligible
    for the ready queue while it is NOT yet in the `completed` set. Once a
    node finishes it is added to `completed` and can never be re-queued, so a
    cycle edge pointing back to an already-completed node is simply not
    followed. That means each node here runs exactly once and execution
    terminates on its own (neither node is type "output" or terminal here, so
    final_output stays empty) - this test's main assertion is that the call
    returns promptly rather than looping forever.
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
    result = await asyncio.wait_for(
        execute_graph(graph=graph, input_text="start", agent_id="agent-cycle"), timeout=5
    )
    assert result == ""


async def test_self_loop_node_terminates_instead_of_hanging():
    graph = {
        "nodes": [
            {"id": "a", "type": "output", "data": {"format": "plain"}},
        ],
        "edges": [{"source": "a", "target": "a"}],
    }
    result = await asyncio.wait_for(
        execute_graph(graph=graph, input_text="loopy", agent_id="agent-self-loop"), timeout=5
    )
    # "a" is its own only incoming edge, so it's never a start node under the
    # normal rule; execute_graph falls back to using nodes[0] as the start.
    assert result == "loopy"
