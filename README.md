# AI Agent Playground

**A visual, open-source platform for building, testing, and comparing AI agents.**

Build agent workflows with a drag-and-drop canvas, test them in real-time with streaming execution, compare outputs side-by-side, and share reusable templates — all running locally with your own API keys or Ollama.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![Next.js](https://img.shields.io/badge/next.js-14+-black.svg)

---

## Features

- **Visual Drag-and-Drop Builder** — Build agent workflows as DAGs using React Flow. 7 node types: Prompt Template, LLM Call, Tool, RAG Retriever, Condition, Output, Multi-Agent Router.
- **Live Agent Testing** — Chat with your agents in real-time. Watch tokens stream in as the agent executes node-by-node, with a full execution trace panel.
- **Side-by-Side Comparison** — Select 2-4 agents, run them on the same input, and compare outputs, token usage, and latency.
- **RAG Pipeline** — Upload documents (PDF, TXT, MD, URLs), chunk and embed them, and query via RAG-powered agents.
- **Multi-Agent Orchestration** — Route between agents using sequential, parallel, or delegation strategies.
- **Multi-Provider LLM Support** — OpenAI, Anthropic, Gemini, and Ollama (local) via litellm.
- **Template Gallery** — Start from 6 built-in templates or save and share your own.
- **Dark Mode** — Built-in theme toggle.

## Architecture

```
┌─────────────────────────────────────────────┐
│                 Frontend                     │
│     Next.js 14+ · React Flow · Tailwind     │
│     shadcn/ui · Zustand · React Query       │
│                                             │
│  Builder │ Playground │ Compare │ Templates │
└─────────────┬───────────────────────────────┘
              │ REST + WebSocket
┌─────────────▼───────────────────────────────┐
│                 Backend                      │
│   FastAPI · SQLAlchemy (async) · litellm    │
│                                             │
│  Agents │ Runs │ RAG │ Templates │ Providers│
│                                             │
│         DAG Execution Engine                │
│   Topological sort · Cycle detection        │
│   Condition branching · Streaming           │
└─────────────┬───────────────────────────────┘
              │
┌─────────────▼───────┐
│  SQLite (WAL mode)  │
│  Local file storage │
└─────────────────────┘
```

## Quick Start

### Prerequisites

- **Node.js** 20+
- **Python** 3.11+
- **Docker & Docker Compose** (optional, for containerized setup)
- At least one LLM API key (OpenAI, Anthropic, or Gemini) OR [Ollama](https://ollama.ai) for local models

### Option 1: Docker Compose (recommended)

```bash
git clone https://github.com/thejenilsoni/ai-agent-playground.git
cd ai-agent-playground

# Copy and edit environment variables
cp .env.example .env
# Edit .env to add your API keys

# Start both services
docker compose up --build
```

Open [http://localhost:3000](http://localhost:3000).

### Option 2: Local Development

**Backend:**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

# Run the server
uvicorn app.main:app --reload --port 8000
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). The API docs are at [http://localhost:8000/docs](http://localhost:8000/docs).

## Configuration

All configuration is done via environment variables. See [`.env.example`](./.env.example) for the full list.

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | Async SQLite connection string | `sqlite+aiosqlite:///./data/playground.db` |
| `CORS_ORIGINS` | Allowed CORS origins (comma-separated) | `http://localhost:3000` |
| `UPLOAD_DIR` | Directory for uploaded documents | `./uploads` |
| `OPENAI_API_KEY` | OpenAI API key | — |
| `ANTHROPIC_API_KEY` | Anthropic API key | — |
| `GEMINI_API_KEY` | Google Gemini API key | — |
| `OLLAMA_BASE_URL` | Ollama server URL | `http://localhost:11434` |
| `NEXT_PUBLIC_API_URL` | Backend URL for frontend | `http://localhost:8000` |
| `NEXT_PUBLIC_WS_URL` | WebSocket URL for frontend | `ws://localhost:8000` |

## Node Types

| Node | Description |
|------|-------------|
| **Prompt Template** | Formats user input with a configurable template using `{{input}}` placeholders |
| **LLM Call** | Sends text to an LLM with model selection, system prompt, and temperature |
| **Tool** | Executes a tool (web search, file operations) and returns results |
| **RAG Retriever** | Queries a knowledge base and returns relevant document chunks |
| **Condition** | Branches execution based on a Python expression (true/false paths) |
| **Output** | Captures the final output of the workflow |
| **Multi-Agent Router** | Routes to other agents using sequential, parallel, or delegate strategies |

## Built-in Templates

| Template | Category | Description |
|----------|----------|-------------|
| Research Assistant | Research | Web search + analysis → structured report |
| Code Reviewer | Development | Code → multi-criteria review with suggestions |
| Document Q&A | RAG | Upload docs → ask questions → grounded answers |
| Text Summarizer | Productivity | Long text → concise summary with key points |
| Multi-Agent Debate | Multi-Agent | Parallel agents argue → judge synthesizes |
| Smart Data Extractor | Productivity | Unstructured text → validated JSON extraction |

## Tech Stack

**Frontend:** Next.js 14+ (App Router), TypeScript, Tailwind CSS, shadcn/ui, React Flow, Zustand, React Query, Framer Motion

**Backend:** FastAPI, SQLAlchemy (async), Pydantic v2, litellm, aiosqlite, WebSockets

**Infra:** Docker Compose, SQLite (WAL mode)

## Project Structure

```
ai-agent-playground/
├── frontend/
│   ├── src/
│   │   ├── app/           # Next.js pages (builder, playground, compare, templates)
│   │   ├── components/    # UI components (builder, playground, shared)
│   │   ├── hooks/         # Custom React hooks
│   │   ├── lib/           # API client, WS client, graph serializer
│   │   ├── stores/        # Zustand state management
│   │   └── types/         # TypeScript type definitions
│   └── public/templates/  # Built-in template JSON files
├── backend/
│   ├── app/
│   │   ├── api/routes/    # REST API endpoints
│   │   ├── engine/        # DAG executor, node handlers, streaming
│   │   ├── llm/           # LLM provider wrapper, model registry
│   │   ├── models/        # SQLAlchemy ORM models
│   │   ├── rag/           # Document loader, splitter, embedder, vector store
│   │   ├── schemas/       # Pydantic request/response schemas
│   │   └── tools/         # Built-in tools (web search, file ops)
│   └── pyproject.toml
├── docker-compose.yml
└── .env.example
```

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md) for guidelines.

## License

[MIT](./LICENSE) — Built with care by [Jenil Soni](https://github.com/thejenilsoni).
