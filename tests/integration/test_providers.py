"""Integration tests for AI providers with mocking.

These tests mock external API calls to test provider behavior in isolation.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from ai_middleware.adapters import OpenAIProvider, AnthropicProvider, LocalProvider
from ai_middleware.adapters.registry import ProviderRegistry


class TestOpenAIProviderMock:
    """Tests for OpenAI Provider with mocked responses."""

    @pytest.mark.asyncio
    async def test_openai_complete_mock(self):
        """Test OpenAI completion with mocked response."""
        provider = OpenAIProvider(api_key="test-key", mock_mode=True)

        result = await provider.complete(
            prompt="Hello, world!",
            model="gpt-4-turbo",
            max_tokens=100,
        )

        assert isinstance(result, str)
        assert len(result) > 0

    @pytest.mark.asyncio
    async def test_openai_chat_mock(self):
        """Test OpenAI chat with mocked response."""
        provider = OpenAIProvider(api_key="test-key", mock_mode=True)

        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "What is Python?"},
        ]

        result = await provider.chat(
            messages=messages,
            model="gpt-4-turbo",
            temperature=0.7,
        )

        assert isinstance(result, str)
        assert len(result) > 0

    @pytest.mark.asyncio
    async def test_openai_embed_mock(self):
        """Test OpenAI embeddings with mocked response."""
        provider = OpenAIProvider(api_key="test-key", mock_mode=True)

        result = await provider.embed(
            input="Hello world",
            model="text-embedding-ada-002",
        )

        assert "data" in result
        assert len(result["data"]) > 0
        assert "embedding" in result["data"][0]

    @pytest.mark.asyncio
    async def test_openai_with_custom_params(self):
        """Test OpenAI with custom parameters."""
        provider = OpenAIProvider(api_key="test-key", mock_mode=True)

        result = await provider.complete(
            prompt="Write a poem",
            model="gpt-4",
            max_tokens=200,
            temperature=0.9,
            top_p=0.8,
        )

        assert isinstance(result, str)

    def test_openai_supported_models(self):
        """Test OpenAI supported models list."""
        provider = OpenAIProvider(api_key="test-key")

        models = provider.supported_models
        assert isinstance(models, list)
        assert len(models) > 0
        assert "gpt-4-turbo" in models
        assert "gpt-3.5-turbo" in models


class TestAnthropicProviderMock:
    """Tests for Anthropic Provider with mocked responses."""

    @pytest.mark.asyncio
    async def test_anthropic_complete_mock(self):
        """Test Anthropic completion with mocked response."""
        provider = AnthropicProvider(api_key="test-key", mock_mode=True)

        result = await provider.complete(
            prompt="Hello, world!",
            model="claude-3-5",
            max_tokens=100,
        )

        assert isinstance(result, str)
        assert len(result) > 0

    @pytest.mark.asyncio
    async def test_anthropic_chat_mock(self):
        """Test Anthropic chat with mocked response."""
        provider = AnthropicProvider(api_key="test-key", mock_mode=True)

        messages = [
            {"role": "user", "content": "Explain quantum computing"},
        ]

        result = await provider.chat(
            messages=messages,
            model="claude-3-5",
            temperature=0.7,
        )

        assert isinstance(result, str)
        assert len(result) > 0

    @pytest.mark.asyncio
    async def test_anthropic_embed_mock(self):
        """Test Anthropic embeddings with mocked response."""
        provider = AnthropicProvider(api_key="test-key", mock_mode=True)

        result = await provider.embed(
            input="Test text",
            model="claude-embed-multilingual-v1",
        )

        assert "data" in result

    def test_anthropic_supported_models(self):
        """Test Anthropic supported models list."""
        provider = AnthropicProvider(api_key="test-key")

        models = provider.supported_models
        assert isinstance(models, list)
        assert len(models) > 0


class TestLocalProviderMock:
    """Tests for Local Provider (Ollama) with mocked responses."""

    @pytest.mark.asyncio
    async def test_local_complete_mock(self):
        """Test Local Ollama completion with mocked response."""
        provider = LocalProvider(
            api_key="",
            base_url="http://localhost:11434",
            mock_mode=True,
        )

        result = await provider.complete(
            prompt="Tell me a joke",
            model="llama2",
            max_tokens=100,
        )

        assert isinstance(result, str)

    @pytest.mark.asyncio
    async def test_local_chat_mock(self):
        """Test Local Ollama chat with mocked response."""
        provider = LocalProvider(
            api_key="",
            base_url="http://localhost:11434",
            mock_mode=True,
        )

        messages = [
            {"role": "user", "content": "Hello"},
        ]

        result = await provider.chat(
            messages=messages,
            model="llama2",
        )

        assert isinstance(result, str)


class TestProviderRegistry:
    """Tests for ProviderRegistry functionality."""

    def test_registry_get_with_mock(self):
        """Test getting provider with mock mode."""
        provider = ProviderRegistry.get(
            "openai",
            api_key="test",
            mock_mode=True,
        )

        assert provider is not None

    def test_registry_get_anthropic_with_mock(self):
        """Test getting Anthropic provider with mock mode."""
        provider = ProviderRegistry.get(
            "anthropic",
            api_key="test",
            mock_mode=True,
        )

        assert provider is not None

    def test_registry_get_local_with_mock(self):
        """Test getting Local provider with mock mode."""
        provider = ProviderRegistry.get(
            "local",
            api_key="",
            base_url="http://localhost:11434",
            mock_mode=True,
        )

        assert provider is not None

    def test_registry_list_all(self):
        """Test listing all registered providers."""
        providers = ProviderRegistry.list_all()

        assert isinstance(providers, list)
        assert "openai" in providers
        assert "anthropic" in providers
        assert "local" in providers


class TestWorkflowIntegration:
    """Integration tests for workflow with mocked providers."""

    @pytest.mark.asyncio
    async def test_workflow_single_node(self):
        """Test workflow with single LLM node."""
        from ai_middleware.core.workflow import WorkflowEngine
        from ai_middleware.models.workflow import WorkflowDefinition, WorkflowNode

        engine = WorkflowEngine()

        # Create a simple workflow with one node
        workflow = WorkflowDefinition(
            name="single-node-test",
            nodes=[
                WorkflowNode(
                    id="generate",
                    type="llm",
                    provider="openai",
                    model="gpt-4-turbo",
                    prompt="Say hello",
                )
            ],
            entry_point="generate",
        )

        # Validate the workflow
        is_valid, errors = engine.validate(workflow)
        assert is_valid, f"Workflow should be valid: {errors}"

    @pytest.mark.asyncio
    async def test_workflow_multiple_nodes(self):
        """Test workflow with multiple nodes."""
        from ai_middleware.core.workflow import WorkflowEngine
        from ai_middleware.models.workflow import WorkflowDefinition, WorkflowNode

        engine = WorkflowEngine()

        # Create workflow with two nodes
        workflow = WorkflowDefinition(
            name="multi-node-test",
            nodes=[
                WorkflowNode(
                    id="node1",
                    type="llm",
                    provider="openai",
                    model="gpt-4-turbo",
                    prompt="First prompt",
                ),
                WorkflowNode(
                    id="node2",
                    type="llm",
                    provider="anthropic",
                    model="claude-3-5",
                    prompt="Second prompt",
                    depends_on=["node1"],
                ),
            ],
            entry_point="node1",
        )

        is_valid, errors = engine.validate(workflow)
        assert is_valid, f"Workflow should be valid: {errors}"

    @pytest.mark.asyncio
    async def test_workflow_with_condition(self):
        """Test workflow with conditional node."""
        from ai_middleware.core.workflow import WorkflowEngine
        from ai_middleware.models.workflow import WorkflowDefinition, WorkflowNode

        engine = WorkflowEngine()

        workflow = WorkflowDefinition(
            name="conditional-test",
            nodes=[
                WorkflowNode(
                    id="check",
                    type="llm",
                    provider="openai",
                    model="gpt-4-turbo",
                    prompt="Is this positive?",
                ),
                WorkflowNode(
                    id="respond",
                    type="llm",
                    provider="openai",
                    model="gpt-4-turbo",
                    prompt="{{check.result}}",
                    depends_on=["check"],
                ),
            ],
            entry_point="check",
        )

        is_valid, errors = engine.validate(workflow)
        assert is_valid, f"Workflow should be valid: {errors}"

    @pytest.mark.asyncio
    async def test_workflow_execution_plan(self):
        """Test getting workflow execution plan."""
        from ai_middleware.core.workflow import WorkflowEngine
        from ai_middleware.models.workflow import WorkflowDefinition, WorkflowNode

        engine = WorkflowEngine()

        workflow = WorkflowDefinition(
            name="plan-test",
            nodes=[
                WorkflowNode(
                    id="a",
                    type="llm",
                    provider="openai",
                    model="gpt-4-turbo",
                    prompt="Task A",
                ),
                WorkflowNode(
                    id="b",
                    type="llm",
                    provider="openai",
                    model="gpt-4-turbo",
                    prompt="Task B",
                    depends_on=["a"],
                ),
                WorkflowNode(
                    id="c",
                    type="llm",
                    provider="openai",
                    model="gpt-4-turbo",
                    prompt="Task C",
                    depends_on=["a"],
                ),
            ],
            entry_point="a",
        )

        plan = engine.get_execution_plan(workflow)

        assert "valid" in plan
        assert plan["valid"] is True
        assert "execution_order" in plan
        assert "a" in plan["execution_order"]


class TestProviderErrorHandling:
    """Tests for provider error handling."""

    @pytest.mark.asyncio
    async def test_openai_invalid_model(self):
        """Test handling of invalid model."""
        provider = OpenAIProvider(api_key="test-key", mock_mode=True)

        # Should still work in mock mode
        result = await provider.complete(
            prompt="test",
            model="invalid-model-12345",
        )

        assert isinstance(result, str)

    def test_provider_initialization_without_key(self):
        """Test provider initialization without API key."""
        # Should work in mock mode
        provider = OpenAIProvider(api_key="", mock_mode=True)
        assert provider.mock_mode is True


class TestCrossProviderIntegration:
    """Tests for cross-provider workflows."""

    @pytest.mark.asyncio
    async def test_openai_to_anthropic_sequence(self):
        """Test sequential calls to different providers."""
        openai = OpenAIProvider(api_key="test", mock_mode=True)
        anthropic = AnthropicProvider(api_key="test", mock_mode=True)

        # First call to OpenAI
        result1 = await openai.complete("Generate a story", model="gpt-4-turbo")
        assert isinstance(result1, str)

        # Then use result with Anthropic
        result2 = await anthropic.complete(f"Summarize: {result1[:50]}", model="claude-3-5")
        assert isinstance(result2, str)

    @pytest.mark.asyncio
    async def test_multiple_providers_same_format(self):
        """Test that all providers return similar response format."""
        providers = [
            OpenAIProvider(api_key="test", mock_mode=True),
            AnthropicProvider(api_key="test", mock_mode=True),
            LocalProvider(api_key="", base_url="http://localhost:11434", mock_mode=True),
        ]

        for provider in providers:
            result = await provider.complete("test", model="test")
            assert isinstance(result, str)