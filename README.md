# AI Middleware

Unified API middleware for multiple LLM providers (OpenAI, Anthropic, Local models).

## Features

- Unified interface for OpenAI, Anthropic, and local LLM providers
- Built on FastAPI with async support
- Redis-based caching and rate limiting
- JWT authentication
- Request validation and retry logic
- Prometheus metrics

## Quick Start

### Local Development

1. Install dependencies:
```bash
pip install uv
uv sync
```

2. Copy environment file:
```bash
cp .env.example .env
# Edit .env with your API keys
```

3. Run with Docker Compose:
```bash
docker-compose up -d
```

Or run directly:
```bash
uv run uvicorn ai_middleware.main:app --reload
```

### API Endpoints

- `POST /api/v1/chat` - Chat completion
- `POST /api/v1/complete` - Text completion
- `POST /api/v1/workflow` - Workflow execution - `GET /health` - Health check

## Project Structure

```
ai-middleware/
├── src/ai_middleware/       # Main source code
│   ├── adapters/            # LLM provider adapters
│   ├── core/                # Core business logic
│   ├── middleware/          # HTTP middleware
│   ├── api/                 # API routes
│   ├── models/              # Pydantic models
│   └── config/              # Configuration
├── tests/                   # Test suite
└── docs/                    # Documentation
```