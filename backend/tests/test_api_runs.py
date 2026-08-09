"""API-level tests for /api/runs (backend/app/api/routes/runs.py).

`create_run` drives the real DAG executor (app/engine/executor.py) - not
mocked, per the task instructions, since it isn't touched by this change.
Graphs that would make a real LLM call go through `app.llm.provider.LLMProvider.complete`,
which is monkeypatched here (same boundary `test_multi_agent_router.py` mocks),
so no test in this file makes a network call or needs an API key.
"""

import pytest

from app.llm.provider import CompletionResult


def _simple_graph(template: str = "Hello, {{input}}!") -> dict:
    """A prompt_template -> output graph. No LLM call involved."""
    return {
        "nodes": [
            {
                "id": "n1",
                "type": "prompt_template",
                "data": {"template": template, "variables": ["input"]},
            },
            {"id": "n2", "type": "output", "data": {"format": "plain"}},
        ],
        "edges": [{"id": "e1", "source": "n1", "target": "n2"}],
    }


def _llm_graph() -> dict:
    """A prompt_template -> llm_call -> output graph."""
    return {
        "nodes": [
            {
                "id": "n1",
                "type": "prompt_template",
                "data": {"template": "{{input}}", "variables": ["input"]},
            },
            {
                "id": "n2",
                "type": "llm_call",
                "data": {
                    "provider": "openai",
                    "model": "gpt-4o-mini",
                    "system_prompt": "Be terse.",
                },
            },
            {"id": "n3", "type": "output", "data": {"format": "plain"}},
        ],
        "edges": [
            {"id": "e1", "source": "n1", "target": "n2"},
            {"id": "e2", "source": "n2", "target": "n3"},
        ],
    }


def _node_error_graph() -> dict:
    """A single tool node referencing a tool that doesn't exist - a deterministic,
    in-process node-level failure (raises ValueError) with no network involved."""
    return {
        "nodes": [{"id": "n1", "type": "tool", "data": {"tool_name": "does_not_exist"}}],
        "edges": [],
    }


async def _create_agent(client, graph: dict, agent_type: str = "text") -> dict:
    resp = await client.post(
        "/api/agents",
        json={"name": "Runnable Agent", "graph_json": graph, "agent_type": agent_type},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.fixture
def fake_llm_complete(monkeypatch):
    """Monkeypatch LLMProvider.complete so llm_call nodes never hit the network."""
    from app.llm.provider import LLMProvider

    calls: list[dict] = []

    async def _fake_complete(
        self, model, messages, *, temperature=0.7, max_tokens=2048, tools=None, stream=False
    ):
        calls.append({"model": model, "messages": messages})
        return CompletionResult(
            content="mocked llm response", tokens_used=7, model=model, provider="openai"
        )

    monkeypatch.setattr(LLMProvider, "complete", _fake_complete)
    return calls


async def test_create_run_simple_graph(client):
    agent = await _create_agent(client, _simple_graph())
    resp = await client.post(
        "/api/runs",
        json={"agent_id": agent["id"], "input_text": "World"},
    )
    assert resp.status_code == 201, resp.text
    run = resp.json()
    assert run["status"] == "completed"
    assert run["output_text"] == "Hello, World!"
    assert run["agent_id"] == agent["id"]
    assert run["error_message"] is None
    assert run["latency_ms"] is not None and run["latency_ms"] >= 0


async def test_create_run_with_llm_call_node_uses_mocked_llm(client, fake_llm_complete):
    agent = await _create_agent(client, _llm_graph())
    resp = await client.post(
        "/api/runs",
        json={"agent_id": agent["id"], "input_text": "Summarize this"},
    )
    assert resp.status_code == 201, resp.text
    run = resp.json()
    assert run["status"] == "completed"
    assert run["output_text"] == "mocked llm response"
    assert len(fake_llm_complete) == 1
    assert fake_llm_complete[0]["messages"][-1].content == "Summarize this"


async def test_create_run_persists_trace(client):
    agent = await _create_agent(client, _simple_graph())
    resp = await client.post(
        "/api/runs",
        json={"agent_id": agent["id"], "input_text": "Trace me"},
    )
    assert resp.status_code == 201
    run_id = resp.json()["id"]

    trace_resp = await client.get(f"/api/runs/{run_id}/trace")
    assert trace_resp.status_code == 200
    trace = trace_resp.json()
    assert len(trace) == 2
    assert [step["node_id"] for step in trace] == ["n1", "n2"]
    assert all(step["status"] == "completed" for step in trace)


async def test_create_run_for_nonexistent_agent_returns_404(client):
    resp = await client.post(
        "/api/runs",
        json={"agent_id": "does-not-exist", "input_text": "hi"},
    )
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Agent not found"


async def test_create_run_missing_input_text_returns_422(client):
    agent = await _create_agent(client, _simple_graph())
    resp = await client.post("/api/runs", json={"agent_id": agent["id"]})
    assert resp.status_code == 422


async def test_create_run_node_level_error_does_not_500(client):
    """A node handler raising (unknown tool) must not bubble up as an HTTP 500 -
    the executor isolates per-node failures and the run is still persisted, with
    the error visible in the trace."""
    agent = await _create_agent(client, _node_error_graph())
    resp = await client.post(
        "/api/runs",
        json={"agent_id": agent["id"], "input_text": "hi"},
    )
    assert resp.status_code == 201, resp.text
    run = resp.json()
    assert run["status"] == "completed"

    trace_resp = await client.get(f"/api/runs/{run['id']}/trace")
    trace = trace_resp.json()
    assert len(trace) == 1
    assert trace[0]["status"] == "error"
    assert "Unknown tool" in trace[0]["error"]


async def test_create_run_cyclic_graph_persists_as_failed(client):
    """A cyclic graph must persist as status="failed" with a clear error message,
    not silently as "completed" with empty output - the executor's upfront cycle
    check raises rather than relying on a streaming-only notification that's a
    no-op for this non-streaming REST endpoint (ws=None)."""
    graph = {
        "nodes": [
            {"id": "a", "type": "prompt_template", "data": {"template": "{{input}}"}},
            {"id": "b", "type": "prompt_template", "data": {"template": "{{input}}"}},
        ],
        "edges": [
            {"id": "e1", "source": "a", "target": "b"},
            {"id": "e2", "source": "b", "target": "a"},
        ],
    }
    agent = await _create_agent(client, graph)
    resp = await client.post(
        "/api/runs",
        json={"agent_id": agent["id"], "input_text": "hi"},
    )
    assert resp.status_code == 201, resp.text
    run = resp.json()
    assert run["status"] == "failed"
    assert run["output_text"] == ""
    assert "cycle" in run["error_message"].lower()


async def test_list_runs_without_filter_returns_all(client):
    agent_a = await _create_agent(client, _simple_graph())
    agent_b = await _create_agent(client, _simple_graph())
    for agent in (agent_a, agent_b):
        resp = await client.post("/api/runs", json={"agent_id": agent["id"], "input_text": "x"})
        assert resp.status_code == 201

    resp = await client.get("/api/runs")
    assert resp.status_code == 200
    runs = resp.json()
    assert len(runs) == 2
    agent_ids = {r["agent_id"] for r in runs}
    assert agent_ids == {agent_a["id"], agent_b["id"]}


async def test_list_runs_filtered_by_agent_id(client):
    agent_a = await _create_agent(client, _simple_graph())
    agent_b = await _create_agent(client, _simple_graph())
    await client.post("/api/runs", json={"agent_id": agent_a["id"], "input_text": "x"})
    await client.post("/api/runs", json={"agent_id": agent_a["id"], "input_text": "y"})
    await client.post("/api/runs", json={"agent_id": agent_b["id"], "input_text": "z"})

    resp = await client.get("/api/runs", params={"agent_id": agent_a["id"]})
    assert resp.status_code == 200
    runs = resp.json()
    assert len(runs) == 2
    assert all(r["agent_id"] == agent_a["id"] for r in runs)


async def test_get_run_found(client):
    agent = await _create_agent(client, _simple_graph())
    create_resp = await client.post("/api/runs", json={"agent_id": agent["id"], "input_text": "hi"})
    run_id = create_resp.json()["id"]

    resp = await client.get(f"/api/runs/{run_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == run_id


async def test_get_run_not_found_returns_404(client):
    resp = await client.get("/api/runs/does-not-exist")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Run not found"


async def test_get_run_trace_not_found_returns_404(client):
    resp = await client.get("/api/runs/does-not-exist/trace")
    assert resp.status_code == 404
