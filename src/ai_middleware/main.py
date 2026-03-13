"""FastAPI application entry point for AI Middleware."""

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ai_middleware.config.settings import get_settings
from ai_middleware.adapters import ProviderRegistry, OpenAIProvider
from ai_middleware.api.routes import complete, chat, embeddings, workflow
from ai_middleware.api.routes import metrics as metrics_router
from ai_middleware.api.exceptions import register_exception_handlers


settings = get_settings()

# Initialize FastAPI app
app = FastAPI(
    title="AI Middleware",
    description="Unified API for multiple AI providers (OpenAI, Anthropic, etc.)",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    openapi_tags=[
        {"name": "completions", "description": "Text completion endpoints"},
        {"name": "chat", "description": "Chat completion endpoints"},
        {"name": "embeddings", "description": "Text embeddings endpoints"},
        {"name": "workflow", "description": "Workflow execution endpoints"},
        {"name": "monitoring", "description": "Monitoring and metrics endpoints"},
        {"name": "health", "description": "Health and status checks"},
    ],
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register exception handlers
register_exception_handlers(app)

# Register routes
app.include_router(complete.router, prefix="/v1", tags=["completions"])
app.include_router(chat.router, prefix="/v1", tags=["chat"])
app.include_router(embeddings.router, prefix="/v1", tags=["embeddings"])
app.include_router(workflow.router, prefix="/v1", tags=["workflow"])
app.include_router(metrics_router.router, tags=["monitoring"])


@app.get("/health")
async def health_check() -> dict:
    """Health check endpoint."""
    providers_data = {}

    for provider_name in ProviderRegistry.list_all():
        try:
            # Create provider instance (no API key needed just to list models)
            # Use empty string for API key - models list is static
            provider = ProviderRegistry.get(provider_name, api_key="")
            model_ids = provider.supported_models

            # Convert model IDs to full model objects with names
            models = []
            for model_id in model_ids:
                # Create a readable name from the model ID
                model_name = model_id.replace('-', ' ').replace('_', ' ').title()
                models.append({
                    "id": model_id,
                    "name": model_name,
                    "provider": provider_name,
                })

            providers_data[provider_name] = models
        except Exception:
            # If provider can't be instantiated, still list it with empty models
            providers_data[provider_name] = []

    return {
        "status": "ok",
        "version": "0.1.0",
        "providers": providers_data,
    }


if __name__ == "__main__":
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level="info" if settings.debug else "warning",
    )