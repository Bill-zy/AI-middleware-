# AI Middleware API Documentation

## Overview

AI Middleware provides a unified API interface for multiple AI providers including OpenAI, Anthropic, and local models (via Ollama). The API follows RESTful conventions and supports various AI operations like chat completion, text completion, embeddings, and workflow execution.

**Base URL:** `http://localhost:8000`

**API Version:** v1.0

---

## Authentication

The API supports optional API key authentication. Configure API keys in the environment:

```bash
export API_KEYS="key1,key2,key3"
```

When API keys are configured, include them in requests:

```bash
curl -H "X-API-Key: your-api-key" http://localhost:8000/health
```

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check endpoint |
| GET | `/docs` | Interactive API documentation (Swagger UI) |
| GET | `/redoc` | Alternative API documentation (ReDoc) |
| GET | `/openapi.json` | OpenAPI 3.0 specification (JSON) |
| POST | `/v1/chat` | Chat completion |
| POST | `/v1/complete` | Text completion |
| POST | `/v1/embeddings` | Create embeddings |
| POST | `/v1/workflow/execute` | Execute a workflow |
| POST | `/v1/workflow/validate` | Validate a workflow |
| GET | `/v1/workflow/list` | List available workflows |
| GET | `/v1/workflow/load/{name}` | Load a workflow |
| POST | `/v1/workflow/plan` | Get execution plan |
| DELETE | `/v1/workflow/{name}` | Delete a workflow |
| POST | `/v1/workflow/save` | Save a workflow |

---

## Endpoint Details

### Health Check

#### GET /health

Check API health status.

**Response:**
```json
{
  "status": "ok",
  "version": "0.1.0",
  "providers": ["openai", "anthropic", "local"]
}
```

---

### Chat Completion

#### POST /v1/chat

Complete a chat conversation using an AI provider.

**Request Body:**
```json
{
  "messages": [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "What is Python?"}
  ],
  "model": "gpt-4-turbo",
  "provider": "openai",
  "max_tokens": 1000,
  "temperature": 0.7,
  "top_p": 1.0,
  "stop": null,
  "stream": false,
  "seed": null
}
```

**Parameters:**
| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| messages | array | Yes | - | List of chat messages |
| model | string | No | gpt-4-turbo | Model identifier |
| provider | string | No | openai | Provider (openai/anthropic/local) |
| max_tokens | integer | No | 1000 | Max tokens to generate (1-32000) |
| temperature | float | No | 0.7 | Sampling temperature (0.0-2.0) |
| top_p | float | No | 1.0 | Nucleus sampling (0.0-1.0) |
| stop | array | No | null | Stop sequences |
| stream | boolean | No | false | Enable streaming |
| seed | integer | No | null | Random seed |

**Response:**
```json
{
  "id": "chat-completion-123",
  "model": "gpt-4-turbo",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Python is a high-level programming language..."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 25,
    "completion_tokens": 150,
    "total_tokens": 175
  },
  "seed": null
}
```

---

### Text Completion

#### POST /v1/complete

Complete a text prompt using an AI provider.

**Request Body:**
```json
{
  "prompt": "Once upon a time",
  "model": "gpt-4-turbo",
  "provider": "openai",
  "max_tokens": 1000,
  "temperature": 0.7,
  "top_p": 1.0,
  "top_k": 0,
  "stop": ["\n\n"],
  "stream": false,
  "presence_penalty": 0.0,
  "frequency_penalty": 0.0,
  "logprobs": null
}
```

**Parameters:**
| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| prompt | string | Yes | - | The prompt to complete |
| model | string | No | gpt-4-turbo | Model identifier |
| provider | string | No | openai | Provider (openai/anthropic/local) |
| max_tokens | integer | No | 1000 | Max tokens (1-32000) |
| temperature | float | No | 0.7 | Sampling temperature (0.0-2.0) |
| top_p | float | No | 1.0 | Nucleus sampling |
| top_k | integer | No | 0 | Top-k sampling |
| stop | array | No | null | Stop sequences |
| stream | boolean | No | false | Enable streaming |
| presence_penalty | float | No | 0.0 | Presence penalty (-2.0 to 2.0) |
| frequency_penalty | float | No | 0.0 | Frequency penalty (-2.0 to 2.0) |

**Response:**
```json
{
  "id": "completion-123",
  "model": "gpt-4-turbo",
  "choices": [
    {
      "index": 0,
      "text": "Once upon a time, in a distant land...",
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 5,
    "completion_tokens": 50,
    "total_tokens": 55
  }
}
```

---

### Embeddings

#### POST /v1/embeddings

Create text embeddings.

**Request Body:**
```json
{
  "input": "The quick brown fox jumps over the lazy dog",
  "model": "text-embedding-ada-002",
  "provider": "openai",
  "encoding_format": "float",
  "dimensions": null
}
```

**Parameters:**
| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| input | string/array | Yes | - | Text or texts to embed |
| model | string | Yes | - | Embedding model |
| provider | string | No | openai | Provider (openai/anthropic) |
| encoding_format | string | No | float | float or base64 |
| dimensions | integer | No | null | Output dimensions (1-3072) |

**Response:**
```json
{
  "model": "text-embedding-ada-002",
  "data": [
    {
      "object": "embedding",
      "embedding": [0.123, -0.456, 0.789, ...],
      "index": 0
    }
  ],
  "usage": {
    "prompt_tokens": 10,
    "total_tokens": 10
  }
}
```

---

### Workflow Execution

#### POST /v1/workflow/execute

Execute a workflow with the given inputs.

**Request Body:**
```json
{
  "workflow": {
    "name": "my-workflow",
    "version": "1.0",
    "nodes": [
      {
        "id": "generate",
        "type": "llm",
        "provider": "openai",
        "model": "gpt-4-turbo",
        "prompt": "Write a story about {{topic}}",
        "depends_on": []
      },
      {
        "id": "summarize",
        "type": "llm",
        "provider": "anthropic",
        "model": "claude-3-5",
        "prompt": "Summarize: {{generate.output}}",
        "depends_on": ["generate"]
      }
    ],
    "entry_point": "generate"
  },
  "inputs": {
    "topic": "a brave knight"
  }
}
```

**Response:**
```json
{
  "success": true,
  "results": [...],
  "final_output": {...},
  "node_outputs": {
    "generate": {...},
    "summarize": {...}
  },
  "error": null
}
```

#### POST /v1/workflow/validate

Validate a workflow definition without executing it.

**Request Body:** WorkflowDefinition object

**Response:**
```json
{
  "valid": true,
  "errors": []
}
```

#### GET /v1/workflow/list

List all available workflows.

**Response:**
```json
{
  "workflows": ["workflow1.yaml", "workflow2.json"],
  "count": 2
}
```

#### POST /v1/workflow/plan

Get the execution plan for a workflow.

**Response:**
```json
{
  "valid": true,
  "errors": [],
  "execution_order": ["node1", "node2"],
  "parallel_groups": [["node1"], ["node2"]]
}
```

---

## Error Responses

The API uses standard HTTP status codes:

| Code | Description |
|------|-------------|
| 200 | Success |
| 400 | Bad Request - Invalid parameters |
| 401 | Unauthorized - Invalid API key |
| 404 | Not Found |
| 422 | Validation Error - Invalid request body |
| 429 | Rate Limit Exceeded |
| 500 | Internal Server Error |
| 503 | Service Unavailable |

**Error Response Format:**
```json
{
  "detail": "Error message describing what went wrong"
}
```

---

## Supported Models

### OpenAI
- `gpt-4-turbo`
- `gpt-4`
- `gpt-3.5-turbo`
- `gpt-3.5`
- `gpt-3-turbo`
- `gpt-3`
- `text-embedding-ada-002`

### Anthropic
- `claude-3-5`
- `claude-3`
- `claude-3-sonnet`
- `claude-3-haiku`

### Local (Ollama)
- `llama2`
- `mistral`
- `codellama`
- Or any model available in your Ollama instance

---

## Rate Limiting

When enabled, the API limits requests to 60 per minute by default. Configure with:

```bash
export RATE_LIMIT_ENABLED=true
export RATE_LIMIT_PER_MINUTE=60
```

---

## CORS

Configure CORS origins:

```bash
export CORS_ORIGINS="http://localhost:3000,http://localhost:8080"
```

---

## Examples

### Python Example

```python
import httpx

async def chat_example():
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/v1/chat",
            json={
                "messages": [{"role": "user", "content": "Hello!"}],
                "model": "gpt-4-turbo",
            },
        )
        print(response.json())
```

### cURL Example

```bash
# Health check
curl http://localhost:8000/health

# Chat completion
curl -X POST http://localhost:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"Hello!"}],"model":"gpt-4-turbo"}'

# With API key
curl -H "X-API-Key: your-key" http://localhost:8000/health
```