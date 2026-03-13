"""Workflow API routes."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ai_middleware.core.storage import WorkflowStorage
from ai_middleware.core.workflow import WorkflowEngine
from ai_middleware.models.workflow import NodeOutput, WorkflowDefinition

router = APIRouter()


class WorkflowExecuteRequest(BaseModel):
    """Request model for workflow execution."""

    workflow: WorkflowDefinition
    inputs: dict[str, str] = {}


class WorkflowExecuteResponse(BaseModel):
    """Response model for workflow execution."""

    success: bool
    results: list[dict] = []
    final_output: dict | None = None
    node_outputs: dict[str, dict] = {}
    error: str | None = None


class WorkflowValidateResponse(BaseModel):
    """Response model for workflow validation."""

    valid: bool
    errors: list[str] = []


class ExecutionPlanResponse(BaseModel):
    """Response model for execution plan."""

    valid: bool
    errors: list[str] = []
    execution_order: list[str] = []
    parallel_groups: list[list[str]] = []


# Initialize storage and engine
_storage = WorkflowStorage()
_engine = WorkflowEngine()


@router.post("/workflow/execute", response_model=WorkflowExecuteResponse)
async def execute_workflow(
    request: WorkflowExecuteRequest,
) -> WorkflowExecuteResponse:
    """Execute a workflow with the given inputs.

    The workflow is executed according to its node dependencies, with support for:
    - Serial execution (nodes depending on previous nodes)
    - Parallel execution (nodes with parallel=True can run concurrently)
    - Conditional branching (nodes with condition expressions)
    - Variable substitution (using {{variable}} or {{node.output.key}} syntax)
    """
    try:
        result = await _engine.execute(request.workflow, request.inputs)

        if not result.get("success", False):
            return WorkflowExecuteResponse(
                success=False,
                results=[],
                final_output=None,
                node_outputs={},
                error=result.get("error", "Unknown error"),
            )

        return WorkflowExecuteResponse(
            success=True,
            results=[
                r.model_dump() if hasattr(r, "model_dump") else r
                for r in result.get("results", [])
            ],
            final_output=result.get("final_output"),
            node_outputs=result.get("node_outputs", {}),
            error=None,
        )

    except Exception as e:
        import traceback

        return WorkflowExecuteResponse(
            success=False,
            results=[],
            final_output=None,
            node_outputs={},
            error=f"Execution error: {str(e)}\n{traceback.format_exc()}",
        )


@router.post("/workflow/validate", response_model=WorkflowValidateResponse)
async def validate_workflow(
    workflow: WorkflowDefinition,
) -> WorkflowValidateResponse:
    """Validate a workflow definition.

    Checks for:
    - Cycle detection in the dependency graph
    - Missing dependencies
    - Valid entry point
    - Node type validation
    """
    try:
        is_valid, errors = _engine.validate(workflow)
        return WorkflowValidateResponse(valid=is_valid, errors=errors)
    except Exception as e:
        return WorkflowValidateResponse(
            valid=False,
            errors=[f"Validation error: {str(e)}"],
        )


@router.get("/workflow/load/{name}", response_model=WorkflowDefinition)
async def load_workflow(name: str) -> WorkflowDefinition:
    """Load a workflow definition from storage.

    Searches for the workflow file in the workflows directory,
    supporting both YAML (.yaml, .yml) and JSON (.json) formats.
    """
    try:
        return _storage.load(name)
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=f"Workflow '{name}' not found",
        )
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error loading workflow: {str(e)}",
        )


@router.get("/workflow/list")
async def list_workflows() -> dict:
    """List all available workflows in storage."""
    try:
        workflows = _storage.list()
        return {"workflows": workflows, "count": len(workflows)}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error listing workflows: {str(e)}",
        )


@router.post(
    "/workflow/plan",
    response_model=ExecutionPlanResponse,
)
async def get_execution_plan(
    workflow: WorkflowDefinition,
) -> ExecutionPlanResponse:
    """Get the execution plan for a workflow without executing it.

    Returns the execution order and parallel execution groups,
    useful for visualizing or validating workflow structure.
    """
    try:
        plan = _engine.get_execution_plan(workflow)

        return ExecutionPlanResponse(
            valid=plan.get("valid", False),
            errors=plan.get("errors", []),
            execution_order=plan.get("execution_order", []),
            parallel_groups=plan.get("parallel_groups", []),
        )
    except Exception as e:
        return ExecutionPlanResponse(
            valid=False,
            errors=[f"Error generating plan: {str(e)}"],
            execution_order=[],
            parallel_groups=[],
        )


@router.delete("/workflow/{name}")
async def delete_workflow(name: str) -> dict:
    """Delete a workflow from storage."""
    try:
        deleted = _storage.delete(name)
        if deleted:
            return {"success": True, "message": f"Workflow '{name}' deleted"}
        else:
            raise HTTPException(
                status_code=404,
                detail=f"Workflow '{name}' not found",
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error deleting workflow: {str(e)}",
        )


@router.post("/workflow/save")
async def save_workflow(workflow: WorkflowDefinition) -> dict:
    """Save a workflow definition to storage."""
    try:
        _storage.save(workflow)
        return {
            "success": True,
            "message": f"Workflow '{workflow.name}' saved",
            "path": str(_storage.get_path(workflow.name)),
        }
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error saving workflow: {str(e)}",
        )