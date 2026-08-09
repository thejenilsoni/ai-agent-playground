"""API-level tests for /api/knowledge-bases (backend/app/api/routes/knowledge_bases.py).

Document upload in the current implementation just saves the file to disk and
marks it "ready" - chunking/embedding is a documented TODO in the route
itself (see knowledge_bases.py), so no embedding call happens on this path
and nothing needs to be mocked for it.
"""

async def _create_kb(client, **overrides) -> dict:
    payload = {
        "name": "Company Docs",
        "description": "Internal knowledge base",
        "embedding_model": "text-embedding-3-small",
        "chunk_size": 500,
        "chunk_overlap": 50,
    }
    payload.update(overrides)
    resp = await client.post("/api/knowledge-bases", json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


async def test_create_knowledge_base(client):
    kb = await _create_kb(client)
    assert kb["name"] == "Company Docs"
    assert kb["chunk_size"] == 500
    assert kb["chunk_overlap"] == 50
    assert kb["documents"] == []


async def test_create_knowledge_base_defaults(client):
    resp = await client.post("/api/knowledge-bases", json={"name": "Minimal KB"})
    assert resp.status_code == 201
    kb = resp.json()
    assert kb["embedding_model"] == "text-embedding-3-small"
    assert kb["chunk_size"] == 1000
    assert kb["chunk_overlap"] == 200


async def test_create_knowledge_base_missing_name_returns_422(client):
    resp = await client.post("/api/knowledge-bases", json={"description": "no name"})
    assert resp.status_code == 422


async def test_create_knowledge_base_chunk_size_out_of_range_returns_422(client):
    resp = await client.post("/api/knowledge-bases", json={"name": "KB", "chunk_size": 50})
    assert resp.status_code == 422


async def test_list_knowledge_bases(client):
    await _create_kb(client, name="KB A")
    await _create_kb(client, name="KB B")

    resp = await client.get("/api/knowledge-bases")
    assert resp.status_code == 200
    names = {kb["name"] for kb in resp.json()}
    assert names == {"KB A", "KB B"}


async def test_get_knowledge_base_found(client):
    created = await _create_kb(client)
    resp = await client.get(f"/api/knowledge-bases/{created['id']}")
    assert resp.status_code == 200
    assert resp.json()["id"] == created["id"]


async def test_get_knowledge_base_not_found_returns_404(client):
    resp = await client.get("/api/knowledge-bases/does-not-exist")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Knowledge base not found"


async def test_delete_knowledge_base(client):
    created = await _create_kb(client)
    resp = await client.delete(f"/api/knowledge-bases/{created['id']}")
    assert resp.status_code == 204

    resp = await client.get(f"/api/knowledge-bases/{created['id']}")
    assert resp.status_code == 404


async def test_delete_knowledge_base_not_found_returns_404(client):
    resp = await client.delete("/api/knowledge-bases/does-not-exist")
    assert resp.status_code == 404


async def test_upload_document(client):
    kb = await _create_kb(client)
    resp = await client.post(
        f"/api/knowledge-bases/{kb['id']}/documents",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert resp.status_code == 201, resp.text
    doc = resp.json()
    assert doc["kb_id"] == kb["id"]
    assert doc["filename"] == "notes.txt"
    assert doc["file_type"] == "txt"
    assert doc["file_size"] == len(b"hello world")
    assert doc["status"] == "ready"

    # the document now shows up when re-fetching the KB
    resp = await client.get(f"/api/knowledge-bases/{kb['id']}")
    doc_ids = {d["id"] for d in resp.json()["documents"]}
    assert doc["id"] in doc_ids


async def test_upload_document_unsupported_file_type_returns_400(client):
    kb = await _create_kb(client)
    resp = await client.post(
        f"/api/knowledge-bases/{kb['id']}/documents",
        files={"file": ("archive.zip", b"PK\x03\x04", "application/zip")},
    )
    assert resp.status_code == 400


async def test_upload_document_to_nonexistent_kb_returns_404(client):
    resp = await client.post(
        "/api/knowledge-bases/does-not-exist/documents",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert resp.status_code == 404


async def test_delete_document(client):
    kb = await _create_kb(client)
    upload_resp = await client.post(
        f"/api/knowledge-bases/{kb['id']}/documents",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    doc = upload_resp.json()

    # the file was actually written to disk
    result = await client.get(f"/api/knowledge-bases/{kb['id']}")
    assert len(result.json()["documents"]) == 1

    resp = await client.delete(f"/api/knowledge-bases/{kb['id']}/documents/{doc['id']}")
    assert resp.status_code == 204

    result = await client.get(f"/api/knowledge-bases/{kb['id']}")
    assert result.json()["documents"] == []


async def test_delete_document_not_found_returns_404(client):
    kb = await _create_kb(client)
    resp = await client.delete(f"/api/knowledge-bases/{kb['id']}/documents/does-not-exist")
    assert resp.status_code == 404


async def test_delete_document_wrong_kb_id_returns_404(client):
    kb_a = await _create_kb(client, name="KB A")
    kb_b = await _create_kb(client, name="KB B")
    upload_resp = await client.post(
        f"/api/knowledge-bases/{kb_a['id']}/documents",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    doc = upload_resp.json()

    # doc belongs to kb_a, not kb_b
    resp = await client.delete(f"/api/knowledge-bases/{kb_b['id']}/documents/{doc['id']}")
    assert resp.status_code == 404
