"""Pydantic models for workflow definitions."""

from pydantic import BaseModel, Field
from typing import Optional, Any


class NodeOutput(BaseModel):
    """Output from a workflow node."""

    node_id: str = Field(..., description="Node identifier")
    node_type: str = Field(..., description="Node type")
    data: dict[str, Any] = Field(default_factory=dict, description="Output data")
    error: Optional[str] = Field(default=None, description="Error message if failed")


class WorkflowNode(BaseModel):
    """Definition of a single node in a workflow."""

    id: str = Field(..., description="Unique node identifier")
    type: str = Field(..., description="Node type (llm/prompt/transform/condition/parallel)")
    provider: str = Field(default="openai", description="AI provider to use")
    model: str = Field(..., description="Model identifier")
    config: dict[str, Any] = Field(default_factory=dict, description="Node-specific configuration")

    # For LLM/Prompt nodes
    prompt: Optional[str] = Field(default=None, description="Template prompt")
    input_variables: dict[str, str] = Field(
        default_factory=dict,
        description="Mapping of input variable names to previous node outputs"
    )

    # For transform nodes
    transform: Optional[str] = Field(default=None, description="Transform expression")

    # For condition nodes
    condition: Optional[str] = Field(default=None, description="Condition expression")

    # Execution control
    parallel: bool = Field(default=False, description="Execute in parallel with dependent nodes")
    depends_on: list[str] = Field(default_factory=list, description="List of node IDs this depends on")


class WorkflowDefinition(BaseModel):
    """Complete workflow definition."""

    name: str = Field(..., description="Workflow name")
    version: str = Field(default="1.0", description="Workflow version")
    description: Optional[str] = Field(default=None, description="Workflow description")
    nodes: list[WorkflowNode] = Field(..., min_length=1, description="List of workflow nodes")

    # Entry point
    entry_point: str = Field(..., description="ID of the entry node")

    # Global configuration
    timeout: int = Field(default=300, ge=1, description="Workflow timeout in seconds")
    retry_on_failure: bool = Field(default=False, description="Retry failed nodes")
    max_retries: int = Field(default=3, ge=1, le=10, description="Maximum retry attempts")