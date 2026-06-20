# Contributing to AI Agent Playground

Thank you for your interest in contributing! This project welcomes contributions of all kinds — bug fixes, new features, documentation, templates, and more.

## Getting Started

1. **Fork** the repository on GitHub
2. **Clone** your fork locally:
   ```bash
   git clone https://github.com/YOUR_USERNAME/ai-agent-playground.git
   cd ai-agent-playground
   ```
3. **Set up** the development environment (see [README.md](./README.md#option-2-local-development))
4. **Create a branch** for your changes:
   ```bash
   git checkout -b feature/your-feature-name
   ```

## Development Setup

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

# Run linting
ruff check app/

# Run type checking
mypy app/

# Run the dev server
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install

# Run linting
npm run lint

# Run the dev server
npm run dev

# Build for production
npm run build
```

## Code Style

### Python (Backend)
- We use **Ruff** for linting and formatting (line length: 100)
- Use **async/await** for all I/O operations
- Follow Pydantic v2 conventions for schemas
- Add type hints to all function signatures

### TypeScript (Frontend)
- Follow the existing ESLint configuration
- Use TypeScript strict mode
- Prefer functional components with hooks
- Use `const` for immutable bindings

### General
- Write descriptive commit messages (imperative mood: "Add feature" not "Added feature")
- Keep PRs focused on a single concern
- Add comments for complex logic, not obvious code

## Pull Request Process

1. **Update documentation** if your change affects the API or user-facing behavior
2. **Ensure linting passes** — `ruff check app/` for Python, `npm run lint` for TypeScript
3. **Ensure type checking passes** — `mypy app/` for Python, `tsc` for TypeScript
4. **Push** your branch and open a PR against `main`
5. **Describe** what your PR does and how to test it
6. Wait for review — we aim to respond within 48 hours

## Adding a New Node Type

To add a new node type to the visual builder:

1. **Backend**: Create a handler in `backend/app/engine/node_handlers/`
2. **Register** it in `backend/app/engine/node_handlers/__init__.py`
3. **Frontend**: Create a React component in `frontend/src/components/builder/nodes/`
4. **Register** it in `frontend/src/components/builder/nodes/index.ts`
5. **Add** the type to `NodeType` in `frontend/src/types/agent.ts`
6. **Add** the schema to `backend/app/schemas/agent.py`

## Adding a Built-in Template

1. Create a JSON file in `frontend/public/templates/`
2. Follow the existing template structure (name, description, category, tags, graph_json)
3. Add an entry to `BUILTIN_TEMPLATE_FILES` in `frontend/src/app/templates/page.tsx`
4. Choose an appropriate icon from lucide-react

## Adding a New LLM Provider

1. Add the provider to the `PROVIDERS` registry in `backend/app/llm/registry.py`
2. Ensure litellm supports the provider (check [litellm docs](https://docs.litellm.ai/docs/providers))
3. Add the API key environment variable to `.env.example`
4. Update the provider list in the frontend settings

## Reporting Bugs

Open a GitHub issue with:
- Clear description of the bug
- Steps to reproduce
- Expected vs actual behavior
- Browser/OS info if frontend-related
- Logs or error messages if available

## Feature Requests

Open a GitHub issue with:
- Description of the feature and why it's useful
- How you envision it working
- Any implementation ideas

## License

By contributing, you agree that your contributions will be licensed under the [MIT License](./LICENSE).
