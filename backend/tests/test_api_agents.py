"""API-level tests for /api/agents (backend/app/api/routes/agents.py).

Uses the `client` fixture from conftest.py: an httpx.AsyncClient talking to
the real FastAPI app in-process (ASGITransport) against an isolated
temp-file SQLite DB, so nothing here touches the real backend/data/playground.db.
"""


def _graph(template: str = "Hello, {{input}}!") -> dict:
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


async def _create_agent(client, **overrides) -> dict:
    payload = {
        "name": "My Agent",
        "description": "A test agent",
        "graph_json": _graph(),
        "agent_type": "text",
        "tags": ["test"],
    }
    payload.update(overrides)
    resp = await client.post("/api/agents", json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


async def test_create_agent(client):
    agent = await _create_agent(client)
    assert agent["name"] == "My Agent"
    assert agent["description"] == "A test agent"
    assert agent["agent_type"] == "text"
    assert agent["tags"] == ["test"]
    assert agent["graph_json"]["nodes"][0]["id"] == "n1"
    assert agent["is_template"] is False
    assert "id" in agent and "created_at" in agent and "updated_at" in agent


async def test_create_agent_missing_name_returns_422(client):
    resp = await client.post(
        "/api/agents",
        json={"graph_json": _graph()},
    )
    assert resp.status_code == 422


async def test_create_agent_invalid_agent_type_returns_422(client):
    resp = await client.post(
        "/api/agents",
        json={"name": "Bad Type Agent", "graph_json": _graph(), "agent_type": "not_a_real_type"},
    )
    assert resp.status_code == 422


async def test_list_agents_returns_newest_first(client):
    first = await _create_agent(client, name="First Agent")
    await _create_agent(client, name="Second Agent")

    resp = await client.get("/api/agents")
    assert resp.status_code == 200
    names = [a["name"] for a in resp.json()]
    assert names.index("Second Agent") < names.index("First Agent")
    assert first["id"] in [a["id"] for a in resp.json()]


async def test_list_agents_empty(client):
    resp = await client.get("/api/agents")
    assert resp.status_code == 200
    assert resp.json() == []


async def test_get_agent_found(client):
    created = await _create_agent(client)
    resp = await client.get(f"/api/agents/{created['id']}")
    assert resp.status_code == 200
    assert resp.json()["id"] == created["id"]


async def test_get_agent_not_found_returns_404(client):
    resp = await client.get("/api/agents/does-not-exist")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Agent not found"


async def test_update_agent_partial_update_preserves_other_fields(client):
    created = await _create_agent(client)
    resp = await client.put(
        f"/api/agents/{created['id']}",
        json={"name": "Renamed Agent"},
    )
    assert resp.status_code == 200
    updated = resp.json()
    assert updated["name"] == "Renamed Agent"
    # untouched fields remain as they were
    assert updated["description"] == created["description"]
    assert updated["graph_json"] == created["graph_json"]
    assert updated["tags"] == created["tags"]


async def test_update_agent_graph_and_tags(client):
    created = await _create_agent(client)
    new_graph = _graph(template="Bye, {{input}}!")
    resp = await client.put(
        f"/api/agents/{created['id']}",
        json={"graph_json": new_graph, "tags": ["updated", "v2"], "agent_type": "rag"},
    )
    assert resp.status_code == 200
    updated = resp.json()
    assert updated["graph_json"]["nodes"][0]["data"]["template"] == "Bye, {{input}}!"
    assert updated["tags"] == ["updated", "v2"]
    assert updated["agent_type"] == "rag"


async def test_update_agent_not_found_returns_404(client):
    resp = await client.put("/api/agents/does-not-exist", json={"name": "X"})
    assert resp.status_code == 404


async def test_delete_agent(client):
    created = await _create_agent(client)
    resp = await client.delete(f"/api/agents/{created['id']}")
    assert resp.status_code == 204

    resp = await client.get(f"/api/agents/{created['id']}")
    assert resp.status_code == 404


async def test_delete_agent_not_found_returns_404(client):
    resp = await client.delete("/api/agents/does-not-exist")
    assert resp.status_code == 404


async def test_duplicate_agent(client):
    created = await _create_agent(client, name="Original", tags=["a", "b"])
    resp = await client.post(f"/api/agents/{created['id']}/duplicate")
    assert resp.status_code == 201
    clone = resp.json()

    assert clone["id"] != created["id"]
    assert clone["name"] == "Original (Copy)"
    assert clone["graph_json"] == created["graph_json"]
    assert clone["tags"] == ["a", "b"]

    # duplicating doesn't mutate the original
    resp = await client.get(f"/api/agents/{created['id']}")
    assert resp.json()["name"] == "Original"

    # both now show up in the list
    resp = await client.get("/api/agents")
    ids = {a["id"] for a in resp.json()}
    assert {created["id"], clone["id"]} <= ids


async def test_duplicate_agent_not_found_returns_404(client):
    resp = await client.post("/api/agents/does-not-exist/duplicate")
    assert resp.status_code == 404
