# AI Agent Playground — Backend

FastAPI service powering the AI Agent Playground: agent CRUD, the DAG execution
engine, RAG pipeline, and streaming run execution over WebSockets.

See the [repository root README](../README.md) for the full project overview,
architecture, and setup instructions.

## Quickstart

```bash
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

## Development

```bash
ruff check app/            # lint
ruff format --check app/   # format check
mypy app/ --no-error-summary  # type-check
pytest                     # tests
```
