"""Exercises the multi-agent router's sequential, parallel, and delegate strategies.

`execute_agent` (backend/app/engine/executor.py) loads agents from the
database, so it is monkeypatched here with a deterministic fake - these tests
never touch a database or make a real LLM call.
"""

import pytest

from app.engine.context import ExecutionContext
from app.engine.node_handlers.multi_agent_router import handle_multi_agent_router
from app.llm.provider import CompletionResult


def _expected_output(agent_id: str, input_text: str) -> str:
    return f"[{agent_id}-output for '{input_text}']"


@pytest.fixture
def fake_execute_agent(monkeypatch):
    """Patches app.engine.executor.execute_agent, recording (agent_id, input) calls."""
    calls: list[tuple[str, str]] = []

    async def _fake(agent_id, input_text, api_keys, ws):
        calls.append((agent_id, input_text))
        return _expected_output(agent_id, input_text)

    import app.engine.executor as executor_mod

    monkeypatch.setattr(executor_mod, "execute_agent", _fake)
    return calls


async def test_router_with_no_agents_returns_placeholder():
    ctx = ExecutionContext(run_id="r0", agent_id="a", input_text="hi")
    result = await handle_multi_agent_router(
        "n0", {"strategy": "sequential", "agent_ids": []}, {}, ctx
    )
    assert result == "[No agents configured in router]"


async def test_unknown_strategy_returns_placeholder(fake_execute_agent):
    ctx = ExecutionContext(run_id="r_unknown", agent_id="a", input_text="hi")
    result = await handle_multi_agent_router(
        "n", {"strategy": "bogus", "agent_ids": ["agentA"]}, {"input": "hi"}, ctx
    )
    assert result == "[Unknown strategy: bogus]"
    assert fake_execute_agent == []  # no agent should have been invoked


# ---------------------------------------------------------------------------
# sequential: agents run one after another, each fed the previous output
# ---------------------------------------------------------------------------


async def test_sequential_chains_outputs_between_agents(fake_execute_agent):
    ctx = ExecutionContext(run_id="r1", agent_id="a", input_text="start")
    result = await handle_multi_agent_router(
        "n1",
        {"strategy": "sequential", "agent_ids": ["agentA", "agentB", "agentC"]},
        {"input": "start"},
        ctx,
    )

    calls = fake_execute_agent
    assert [agent_id for agent_id, _ in calls] == ["agentA", "agentB", "agentC"]
    # first agent gets the original task input
    assert calls[0][1] == "start"
    # each subsequent agent's input is the previous agent's output (chained, not fan-out)
    assert calls[1][1] == _expected_output("agentA", "start")
    assert calls[2][1] == _expected_output("agentB", calls[1][1])
    # router's return value is the last agent's output
    assert result == _expected_output("agentC", calls[2][1])


async def test_sequential_stops_early_when_cancelled(fake_execute_agent):
    ctx = ExecutionContext(run_id="r_cancel", agent_id="a", input_text="start")
    ctx.cancelled = True
    result = await handle_multi_agent_router(
        "n",
        {"strategy": "sequential", "agent_ids": ["agentA", "agentB"]},
        {"input": "start"},
        ctx,
    )
    assert fake_execute_agent == []
    assert result == ""


# ---------------------------------------------------------------------------
# parallel: agents run concurrently on the same input, results combined
# ---------------------------------------------------------------------------


async def test_parallel_runs_all_agents_with_the_same_original_input(fake_execute_agent):
    ctx = ExecutionContext(run_id="r2", agent_id="a", input_text="start")
    result = await handle_multi_agent_router(
        "n2",
        {"strategy": "parallel", "agent_ids": ["agentA", "agentB", "agentC"]},
        {"input": "start"},
        ctx,
    )

    calls = fake_execute_agent
    assert len(calls) == 3
    # unlike sequential, every agent gets the same, un-chained input
    assert all(input_text == "start" for _, input_text in calls)
    assert {agent_id for agent_id, _ in calls} == {"agentA", "agentB", "agentC"}

    # aggregated output contains each agent's contribution
    for agent_id in ("agentA", "agentB", "agentC"):
        assert _expected_output(agent_id, "start") in result


async def test_parallel_reports_individual_agent_failures_without_failing_the_rest(monkeypatch):
    async def flaky(agent_id, input_text, api_keys, ws):
        if agent_id == "agentB":
            raise RuntimeError("boom")
        return f"ok-{agent_id}"

    import app.engine.executor as executor_mod

    monkeypatch.setattr(executor_mod, "execute_agent", flaky)

    ctx = ExecutionContext(run_id="r_fail", agent_id="a", input_text="start")
    result = await handle_multi_agent_router(
        "n",
        {"strategy": "parallel", "agent_ids": ["agentA", "agentB", "agentC"]},
        {"input": "start"},
        ctx,
    )
    assert "ok-agentA" in result
    assert "ok-agentC" in result
    assert "failed: boom" in result


# ---------------------------------------------------------------------------
# delegate: an LLM decision step routes to exactly one agent
# ---------------------------------------------------------------------------


async def test_delegate_routes_only_to_the_llm_selected_agent(fake_execute_agent):
    class FakeLLM:
        async def complete(self, model, messages, temperature=0):
            # sanity-check the router built a sensible routing prompt
            assert "1. Agent agentA" in messages[0].content
            assert "2. Agent agentB" in messages[0].content
            return CompletionResult(content="2", model=model)  # choose agent index 2 -> agentB

    ctx = ExecutionContext(run_id="r3", agent_id="a", input_text="start")
    ctx.llm_provider = FakeLLM()
    result = await handle_multi_agent_router(
        "n3",
        {"strategy": "delegate", "agent_ids": ["agentA", "agentB", "agentC"]},
        {"input": "start"},
        ctx,
    )

    calls = fake_execute_agent
    assert len(calls) == 1
    assert calls[0] == ("agentB", "start")
    assert result == _expected_output("agentB", "start")


async def test_delegate_falls_back_to_first_agent_on_unparseable_response(fake_execute_agent):
    class GarbageLLM:
        async def complete(self, model, messages, temperature=0):
            return CompletionResult(content="not-a-number", model=model)

    ctx = ExecutionContext(run_id="r4", agent_id="a", input_text="start")
    ctx.llm_provider = GarbageLLM()
    result = await handle_multi_agent_router(
        "n4",
        {"strategy": "delegate", "agent_ids": ["agentA", "agentB"]},
        {"input": "start"},
        ctx,
    )
    calls = fake_execute_agent
    assert len(calls) == 1
    assert calls[0][0] == "agentA"
    assert result == _expected_output("agentA", "start")


async def test_delegate_falls_back_to_first_agent_on_out_of_range_choice(fake_execute_agent):
    class OutOfRangeLLM:
        async def complete(self, model, messages, temperature=0):
            return CompletionResult(content="99", model=model)

    ctx = ExecutionContext(run_id="r5", agent_id="a", input_text="start")
    ctx.llm_provider = OutOfRangeLLM()
    result = await handle_multi_agent_router(
        "n5",
        {"strategy": "delegate", "agent_ids": ["agentA", "agentB"]},
        {"input": "start"},
        ctx,
    )
    assert fake_execute_agent[0][0] == "agentA"
