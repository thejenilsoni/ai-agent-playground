"""API-level tests for /api/templates (backend/app/api/routes/templates.py)."""


def _graph() -> dict:
    return {
        "nodes": [
            {
                "id": "n1",
                "type": "prompt_template",
                "data": {"template": "{{input}}", "variables": ["input"]},
            },
            {"id": "n2", "type": "output", "data": {"format": "plain"}},
        ],
        "edges": [{"id": "e1", "source": "n1", "target": "n2"}],
    }


async def _create_template(client, **overrides) -> dict:
    payload = {
        "name": "Research Assistant",
        "description": "Helps with research",
        "graph_json": _graph(),
        "category": "research",
        "author": "tester",
    }
    payload.update(overrides)
    resp = await client.post("/api/templates", json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


async def test_create_template(client):
    template = await _create_template(client)
    assert template["name"] == "Research Assistant"
    assert template["category"] == "research"
    assert template["download_count"] == 0
    assert template["is_builtin"] is False
    assert template["graph_json"] == _graph()


async def test_create_template_missing_name_returns_422(client):
    resp = await client.post("/api/templates", json={"graph_json": _graph()})
    assert resp.status_code == 422


async def test_list_templates(client):
    await _create_template(client, name="A", category="research")
    await _create_template(client, name="B", category="coding")

    resp = await client.get("/api/templates")
    assert resp.status_code == 200
    names = {t["name"] for t in resp.json()}
    assert names == {"A", "B"}


async def test_list_templates_filtered_by_category(client):
    await _create_template(client, name="A", category="research")
    await _create_template(client, name="B", category="coding")
    await _create_template(client, name="C", category="research")

    resp = await client.get("/api/templates", params={"category": "research"})
    assert resp.status_code == 200
    names = {t["name"] for t in resp.json()}
    assert names == {"A", "C"}


async def test_list_templates_unknown_category_returns_empty(client):
    await _create_template(client)
    resp = await client.get("/api/templates", params={"category": "nonexistent"})
    assert resp.status_code == 200
    assert resp.json() == []


async def test_get_template_found_and_increments_download_count(client):
    created = await _create_template(client)
    assert created["download_count"] == 0

    resp = await client.get(f"/api/templates/{created['id']}")
    assert resp.status_code == 200
    assert resp.json()["download_count"] == 1

    resp = await client.get(f"/api/templates/{created['id']}")
    assert resp.json()["download_count"] == 2


async def test_get_template_not_found_returns_404(client):
    resp = await client.get("/api/templates/does-not-exist")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Template not found"


async def test_import_template_creates_agent_matching_template_graph(client):
    template = await _create_template(client, name="Importable", graph_json=_graph())

    resp = await client.post(f"/api/templates/{template['id']}/import")
    assert resp.status_code == 201, resp.text
    agent = resp.json()

    assert agent["name"] == template["name"]
    assert agent["description"] == template["description"]
    assert agent["graph_json"] == template["graph_json"]
    assert agent["agent_type"] == "text"

    # The imported agent is a real, independent agent - it shows up via the agents API.
    get_resp = await client.get(f"/api/agents/{agent['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["graph_json"] == _graph()


async def test_import_template_increments_download_count(client):
    template = await _create_template(client)
    assert template["download_count"] == 0

    await client.post(f"/api/templates/{template['id']}/import")

    resp = await client.get(f"/api/templates/{template['id']}")
    # +1 from the import, +1 from this get
    assert resp.json()["download_count"] == 2


async def test_import_template_not_found_returns_404(client):
    resp = await client.post("/api/templates/does-not-exist/import")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Template not found"


async def test_delete_template(client):
    created = await _create_template(client)
    resp = await client.delete(f"/api/templates/{created['id']}")
    assert resp.status_code == 204

    resp = await client.get(f"/api/templates/{created['id']}")
    assert resp.status_code == 404


async def test_delete_template_not_found_returns_404(client):
    resp = await client.delete("/api/templates/does-not-exist")
    assert resp.status_code == 404
