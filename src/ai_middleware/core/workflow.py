"""Workflow engine core for executing workflow definitions."""

import asyncio
from typing import Any

from ai_middleware.adapters.base import BaseProvider
from ai_middleware.adapters.registry import ProviderRegistry
from ai_middleware.core.graph import (
    build_graph,
    detect_cycles,
    get_execution_order,
    validate_workflow,
)
from ai_middleware.core.sandbox import evaluate_condition, transform_value
from ai_middleware.core.template import render_prompt
from ai_middleware.models.workflow import (
    NodeOutput,
    WorkflowDefinition,
    WorkflowNode,
)


class WorkflowEngine:
    """Workflow execution engine."""

    def __init__(self, provider_registry: type[ProviderRegistry] | None = None):
        """Initialize the workflow engine.

        Args:
            provider_registry: Provider registry to use (defaults to global)
        """
        self._provider_registry = provider_registry or ProviderRegistry

    async def execute(
        self,
        workflow: WorkflowDefinition,
        inputs: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute a workflow with the given inputs.

        Args:
            workflow: The workflow definition
            inputs: Input variables for the workflow

        Returns:
            Dictionary containing execution results
        """
        # Validate the workflow first
        is_valid, errors = self.validate(workflow)
        if not is_valid:
            return {
                "success": False,
                "error": f"Workflow validation failed: {'; '.join(errors)}",
                "results": [],
            }

        # Build node lookup
        node_map: dict[str, WorkflowNode] = {node.id: node for node in workflow.nodes}

        # Initialize execution state
        context = {**inputs}
        node_outputs: dict[str, NodeOutput] = {}
        results: list[NodeOutput] = []

        # Execute nodes in dependency order
        execution_order = self._get_execution_order(workflow)

        # Group nodes by execution level (parallel execution)
        execution_levels = self._group_by_level(
            workflow.nodes,
            workflow.entry_point,
        )

        # Execute level by level
        for level in execution_levels:
            # Execute nodes in the same level in parallel
            level_tasks = []
            level_nodes = []

            for node_id in level:
                node = node_map.get(node_id)
                if node:
                    level_tasks.append(
                        self._execute_node(node, context, node_outputs)
                    )
                    level_nodes.append(node_id)

            # Run parallel executions
            if level_tasks:
                level_results = await asyncio.gather(*level_tasks, return_exceptions=True)

                for node_id, result in zip(level_nodes, level_results):
                    if isinstance(result, Exception):
                        node_output = NodeOutput(
                            node_id=node_id,
                            node_type=node_map[node_id].type if node_id in node_map else "unknown",
                            data={},
                            error=str(result),
                        )
                    else:
                        node_output = result

                    node_outputs[node_id] = node_output
                    results.append(node_output)

                    # Add output to context for dependent nodes
                    context[node_id] = node_output.data
                    if node_output.data:
                        for key, value in node_output.data.items():
                            context[f"{node_id}.{key}"] = value

        # Determine final output
        final_output = None
        if workflow.entry_point in node_outputs:
            final_output = node_outputs[workflow.entry_point].data

        return {
            "success": True,
            "results": results,
            "final_output": final_output,
            "node_outputs": {
                node_id: output.model_dump()
                for node_id, output in node_outputs.items()
            },
        }

    async def _execute_node(
        self,
        node: WorkflowNode,
        context: dict[str, Any],
        node_outputs: dict[str, NodeOutput],
    ) -> NodeOutput:
        """Execute a single workflow node.

        Args:
            node: The node to execute
            context: Global execution context
            node_outputs: Previously executed node outputs

        Returns:
            Node execution output
        """
        # Check condition (if any)
        if node.condition:
            should_execute = self._evaluate_condition(node.condition, context)
            if not should_execute:
                return NodeOutput(
                    node_id=node.id,
                    node_type=node.type,
                    data={"skipped": True, "reason": "Condition not met"},
                )

        # Resolve dependencies are met
        deps_not_met = [
            dep for dep in node.depends_on if dep not in node_outputs
        ]
        if deps_not_met:
            return NodeOutput(
                node_id=node.id,
                node_type=node.type,
                data={},
                error=f"Dependencies not met: {deps_not_met}",
            )

        try:
            # Execute based on node type
            if node.type in ("llm", "prompt"):
                result = await self._execute_llm_node(node, context, node_outputs)
            elif node.type == "transform":
                result = await self._execute_transform_node(node, context)
            elif node.type == "condition":
                result = await self._execute_condition_node(node, context)
            else:
                result = {"error": f"Unknown node type: {node.type}"}

            return NodeOutput(
                node_id=node.id,
                node_type=node.type,
                data=result if isinstance(result, dict) else {"output": result},
            )

        except Exception as e:
            return NodeOutput(
                node_id=node.id,
                node_type=node.type,
                data={},
                error=str(e),
            )

    async def _execute_llm_node(
        self,
        node: WorkflowNode,
        context: dict[str, Any],
        node_outputs: dict[str, NodeOutput],
    ) -> dict[str, Any]:
        """Execute an LLM node.

        Args:
            node: The LLM node
            context: Execution context
            node_outputs: Previous node outputs

        Returns:
            LLM response data
        """
        # Render prompt with variables
        prompt = render_prompt(
            node.prompt or "",
            context,
            {k: v.data for k, v in node_outputs.items()},
        )

        # Get the provider
        provider = self._get_provider(node.provider)

        # Execute the LLM call
        result = await provider.complete(
            prompt=prompt,
            model=node.model,
            **node.config,
        )

        return {
            "output": result,
            "prompt": prompt,
            "model": node.model,
        }

    async def _execute_transform_node(
        self,
        node: WorkflowNode,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute a transform node.

        Args:
            node: The transform node
            context: Execution context

        Returns:
            Transformed result
        """
        if not node.transform:
            return {"error": "No transform expression defined"}

        # Evaluate the transform expression
        result = transform_value(node.transform, context)

        return {"output": result, "transform": node.transform}

    async def _execute_condition_node(
        self,
        node: WorkflowNode,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute a condition node.

        Args:
            node: The condition node
            context: Execution context

        Returns:
            Condition result
        """
        if not node.condition:
            return {"output": False, "error": "No condition defined"}

        # Evaluate the condition
        result = evaluate_condition(node.condition, context)

        return {"output": result, "condition": node.condition}

    def _get_provider(self, provider_name: str) -> BaseProvider:
        """Get a provider instance.

        Args:
            provider_name: Name of the provider

        Returns:
            Provider instance企
        """
        # This would normally get credentials from settings
        # For now, return a mock or configured provider
        return self._provider_registry.get(provider_name)

    def _evaluate_condition(
        self,
        condition: str,
        context: dict[str, Any],
    ) -> bool:
        """Evaluate a node's condition.

        Args:
            condition: Condition expression
            context: Evaluation context

        Returns:
            True if condition passes
        """
        return evaluate_condition(condition, context)

    def _get_execution_order(self, workflow: WorkflowDefinition) -> list[str]:
        """Get the execution order of nodes.

        Args:
            workflow: The workflow definition

        Returns:
            List of node IDs in execution order
        """
        nodes_dict = [node.model_dump() for node in workflow.nodes]
        return get_execution_order(nodes_dict, workflow.entry_point)

    def _group_by_level(
        self,
        nodes: list[WorkflowNode],
        entry_point: str,
    ) -> list[list[str]]:
        """Group nodes by execution level (for parallel execution).

        Args:
            nodes: List of workflow nodes
            entry_point: Entry point node ID

        Returns:
            List of level lists, each containing node IDs that can run in parallel
        """
        nodes_dict = [n.model_dump() for n in nodes]
        node_map = {n.id: n for n in nodes}

        # Calculate in-degrees
        in_degree: dict[str, int] = {n.id: 0 for n in nodes}
        for node in nodes:
            for dep in node.depends_on:
                if dep in in_degree:
                    in_degree[node.id] += 1

        levels: list[list[str]] = []
        processed: set[str] = set()
        remaining = {n.id for n in nodes}

        while remaining:
            # Find all nodes with no pending dependencies
            current_level = [
                node_id for node_id in remaining
                if in_degree[node_id] == 0 or all(
                    dep in processed for dep in node_map[node_id].depends_on
                )
            ]

            if not current_level:
                break

            levels.append(current_level)

            # Mark as processed
            for node_id in current_level:
                processed.add(node_id)
                remaining.discard(node_id)

            # Update in-degrees
            for node_id in current_level:
                for dependent in nodes:
                    if node_id in dependent.depends_on:
                        in_degree[dependent.id] -= 1

        return levels

    def validate(self, workflow: WorkflowDefinition) -> tuple[bool, list[str]]:
        """Validate a workflow definition.

        Args:
            workflow: The workflow to validate

        Returns:
            Tuple of (is_valid, error_messages)
        """
        # Check entry point exists
        node_ids = {node.id for node in workflow.nodes}
        if workflow.entry_point not in node_ids:
            return False, [f"Entry point '{workflow.entry_point}' not found"]

        # Validate using graph utilities
        nodes_dict = [node.model_dump() for node in workflow.nodes]
        return validate_workflow(nodes_dict, workflow.entry_point)

    def get_execution_plan(
        self,
        workflow: WorkflowDefinition,
    ) -> dict[str, Any]:
        """Get the execution plan for a workflow without executing it.

        Args:
            workflow: The workflow definition

        Returns:
            Dictionary containing execution plan details
        """
        is_valid, errors = self.validate(workflow)
        if not is_valid:
            return {
                "valid": False,
                "errors": errors,
                "execution_order": [],
                "parallel_groups": [],
            }

        nodes_dict = [node.model_dump() for node in workflow.nodes]
        execution_order = get_execution_order(nodes_dict, workflow.entry_point)
        parallel_groups = self._group_by_level(
            workflow.nodes,
            workflow.entry_point,
        )

        return {
            "valid": True,
            "errors": [],
            "execution_order": execution_order,
            "parallel_groups": parallel_groups,
        }