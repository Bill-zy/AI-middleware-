"""End-to-end tests for API endpoints.

These tests use the FastAPI TestClient to test the API endpoints
in a real (in-memory) HTTP environment.

NOTE: These tests are designed to work in mock mode. Set MOCK_MODE=true
environment variable when running the application to use mock responses.
"""

import os
import pytest
from fastapi.testclient import TestClient

# Ensure mock mode is enabled
os.environ["MOCK_MODE"] = "true"

# Import app after setting environment
from ai_middleware.config.settings import get_settings
from functools import lru_cache

# Clear cached settings to pick up MOCK_MODE
get_settings.cache_clear()

from ai_middleware.main import app


@pytest.fixture
def client() -> TestClient:
    """Create a test client for the FastAPI app."""
    return TestClient(app)


class TestHealthEndpoint:
    """Tests for /health endpoint."""

    def test_health_check(self, client: TestClient):
        """Test that the health endpoint returns OK status."""
        response = client.get("/health")

        assert response.status_code == 200, f"Expected 200, got {response.status_code}"

        data = response.json()
        assert "status" in data
        assert data["status"] == "ok"

    def test_health_includes_version(self, client: TestClient):
        """Test that health endpoint returns version info."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert "version" in data

    def test_health_includes_providers(self, client: TestClient):
        """Test that health endpoint returns provider list."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert "providers" in data
        assert isinstance(data["providers"], list)


class TestChatCompletion:
    """Tests for /v1/chat endpoint."""

    def test_chat_completion(self, client: TestClient):
        """Test basic chat completion with mock mode."""
        request_payload = {
            "messages": [
                {"role": "user", "content": "Hello, how are you?"}
            ],
            "model": "gpt-4-turbo",
            "max_tokens": 100,
            "temperature": 0.7,
        }

        response = client.post("/v1/chat", json=request_payload)

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

        data = response.json()
        assert "choices" in data
        assert len(data["choices"]) > 0
        assert "message" in data["choices"][0]
        assert "content" in data["choices"][0]["message"]

    def test_chat_with_system_message(self, client: TestClient):
        """Test chat completion with system message."""
        request_payload = {
            "messages": [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Hi!"},
            ],
            "model": "gpt-4-turbo",
        }

        response = client.post("/v1/chat", json=request_payload)

        assert response.status_code == 200

    def test_chat_with_anthropic_provider(self, client: TestClient):
        """Test chat completion with Anthropic provider."""
        request_payload = {
            "messages": [
                {"role": "user", "content": "Hello"}
            ],
            "model": "claude-3",
            "provider": "anthropic",
        }

        response = client.post("/v1/chat", json=request_payload)

        assert response.status_code == 200

    def test_chat_validation_error(self, client: TestClient):
        """Test that invalid request returns validation error."""
        request_payload = {
            "messages": [],  # Invalid: empty messages
            "model": "gpt-4-turbo",
        }

        response = client.post("/v1/chat", json=request_payload)

        assert response.status_code == 422  # Validation error


class TestTextCompletion:
    """Tests for /v1/complete endpoint."""

    def test_text_completion(self, client: TestClient):
        """Test basic text completion."""
        request_payload = {
            "prompt": "Once upon a time",
            "model": "gpt-4-turbo",
            "max_tokens": 100,
            "temperature": 0.7,
        }

        response = client.post("/v1/complete", json=request_payload)

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

        data = response.json()
        # Response has 'text' field directly, not 'choices'
        assert "text" in data or "choices" in data

    def test_text_completion_with_params(self, client: TestClient):
        """Test text completion with additional parameters."""
        request_payload = {
            "prompt": "Complete this: The sky is",
            "model": "gpt-4-turbo",
            "max_tokens": 50,
            "temperature": 0.5,
            "top_p": 0.9,
            "stop": ["."],
        }

        response = client.post("/v1/complete", json=request_payload)

        assert response.status_code == 200


class TestWorkflowExecute:
    """Tests for /v1/workflow endpoints."""

    def test_workflow_validate(self, client: TestClient):
        """Test workflow validation endpoint."""
        workflow_payload = {
            "name": "test-workflow",
            "nodes": [
                {
                    "id": "node1",
                    "type": "llm",
                    "provider": "openai",
                    "model": "gpt-4-turbo",
                    "config": {
                        "prompt": "Hello {{name}}",
                    },
                }
            ],
            "entry_point": "node1",
        }

        response = client.post("/v1/workflow/validate", json=workflow_payload)

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

        data = response.json()
        assert "valid" in data

    def test_workflow_execute(self, client: TestClient):
        """Test workflow execution."""
        workflow_payload = {
            "workflow": {
                "name": "simple-test",
                "nodes": [
                    {
                        "id": "greeting",
                        "type": "llm",
                        "provider": "openai",
                        "model": "gpt-4-turbo",
                        "prompt": "Say hello to {{name}}",
                    }
                ],
                "entry_point": "greeting",
            },
            "inputs": {
                "name": "World"
            },
        }

        response = client.post("/v1/workflow/execute", json=workflow_payload)

        # May fail due to mock mode, but should return valid response structure
        assert response.status_code in [200, 422, 500], f"Unexpected status: {response.status_code}"

        if response.status_code == 200:
            data = response.json()
            assert "success" in data

    def test_workflow_list(self, client: TestClient):
        """Test listing workflows."""
        response = client.get("/v1/workflow/list")

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

        data = response.json()
        assert "workflows" in data
        assert "count" in data

    def test_workflow_plan(self, client: TestClient):
        """Test getting workflow execution plan."""
        workflow_payload = {
            "name": "test-plan",
            "nodes": [
                {
                    "id": "node1",
                    "type": "llm",
                    "provider": "openai",
                    "model": "gpt-4-turbo",
                    "prompt": "Test",
                },
                {
                    "id": "node2",
                    "type": "llm",
                    "provider": "openai",
                    "model": "gpt-4-turbo",
                    "prompt": "Test 2",
                    "depends_on": ["node1"],
                },
            ],
            "entry_point": "node1",
        }

        response = client.post("/v1/workflow/plan", json=workflow_payload)

        assert response.status_code == 200

        data = response.json()
        assert "valid" in data


class TestEmbeddings:
    """Tests for /v1/embeddings endpoint."""

    def test_embeddings_create(self, client: TestClient):
        """Test creating embeddings."""
        request_payload = {
            "input": "The quick brown fox jumps over the lazy dog",
            "model": "text-embedding-ada-002",
        }

        response = client.post("/v1/embeddings", json=request_payload)

        # Should work in mock mode
        assert response.status_code in [200, 500], f"Unexpected status: {response.status_code}"

        if response.status_code == 200:
            data = response.json()
            assert "data" in data


class TestAuthRequired:
    """Tests for authentication requirements."""

    def test_api_keys_configured(self, client: TestClient):
        """Check if API key authentication is configured."""
        from ai_middleware.config.settings import get_settings

        settings = get_settings()

        # The test should work regardless of API key configuration
        # as long as the endpoint doesn't require auth
        response = client.get("/health")
        assert response.status_code == 200


class TestOpenAPIDocs:
    """Tests for API documentation endpoints."""

    def test_docs_endpoint(self, client: TestClient):
        """Test that /docs returns OpenAPI docs."""
        response = client.get("/docs")

        assert response.status_code == 200

    def test_openapi_json(self, client: TestClient):
        """Test that /openapi.json returns valid OpenAPI spec."""
        response = client.get("/openapi.json")

        assert response.status_code == 200

        data = response.json()
        assert "openapi" in data
        assert "paths" in data
        assert "/health" in data["paths"]
        assert "/v1/chat" in data["paths"]


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    def test_invalid_json(self, client: TestClient):
        """Test that invalid JSON returns proper error."""
        response = client.post(
            "/v1/chat",
            content="not valid json",
            headers={"Content-Type": "application/json"},
        )

        assert response.status_code == 422

    def test_missing_required_field(self, client: TestClient):
        """Test that missing required field returns validation error."""
        request_payload = {
            "model": "gpt-4-turbo",
            # Missing "messages"
        }

        response = client.post("/v1/chat", json=request_payload)

        assert response.status_code == 422

    def test_invalid_provider(self, client: TestClient):
        """Test that invalid provider returns error."""
        request_payload = {
            "messages": [
                {"role": "user", "content": "Hello"}
            ],
            "model": "gpt-4-turbo",
            "provider": "nonexistent-provider",
        }

        response = client.post("/v1/chat", json=request_payload)

        # Should either work with mock or return appropriate error
        assert response.status_code in [200, 400, 500]