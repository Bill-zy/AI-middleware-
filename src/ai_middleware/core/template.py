"""Prompt template engine with variable substitution."""

import re
from typing import Any


class PromptTemplate:
    """Template engine for rendering prompts with variable substitution."""

    # Pattern to match {{variable}} or {{node.output.key}} syntax
    VARIABLE_PATTERN = re.compile(r"\{\{([^}]+)\}\}")

    def __init__(self, template: str | None = None):
        """Initialize the template.

        Args:
            template: The template string with {{variable}} placeholders
        """
        self._template = template

    @classmethod
    def render(cls, template: str, variables: dict[str, Any]) -> str:
        """Render a template with variable substitution.

        Supports two syntaxes:
        - {{variable}} - direct variable lookup
        - {{node.output.key}} - nested lookup from node outputs

        Args:
            template: The template string with placeholders
            variables: Dictionary of variables for substitution

        Returns:
            Rendered string with all placeholders replaced

        Example:
            >>> PromptTemplate.render("Hello {{name}}!", {"name": "World"})
            'Hello World!'

            >>> PromptTemplate.render("Result: {{step1.output}}", {"step1": {"output": "done"}})
            'Result: done'
        """
        instance = cls(template)
        return instance.substitute(variables)

    def substitute(self, variables: dict[str, Any]) -> str:
        """Substitute variables in the template.

        Args:
            variables: Dictionary of variables for substitution

        Returns:
            Rendered string
        """
        if self._template is None:
            return ""

        result = self._template

        # Find all placeholders
        matches = self.VARIABLE_PATTERN.findall(self._template)

        for match in matches:
            placeholder = f"{{{{ {match} }}}}" if " " in match else f"{{{{{match}}}}}"
            value = self._resolve_value(match.strip(), variables)

            if value is not None:
                result = result.replace(placeholder, str(value))

        return result

    def _resolve_value(self, path: str, variables: dict[str, Any]) -> Any:
        """Resolve a value from the variables dict using dot notation.

        Args:
            path: Variable path (e.g., "name" or "node.output.key")
            variables: Variables dictionary

        Returns:
            Resolved value or original placeholder if not found
        """
        # Try direct lookup first
        if path in variables:
            return variables[path]

        # Try nested lookup (e.g., "node.output.key")
        parts = path.split(".")
        value = variables

        for part in parts:
            if isinstance(value, dict) and part in value:
                value = value[part]
            elif isinstance(value, Any) and hasattr(value, part):
                value = getattr(value, part)
            else:
                return None

        return value

    def extract_variables(self) -> list[str]:
        """Extract all variable names from the template.

        Returns:
            List of variable names found in the template
        """
        if self._template is None:
            return []

        matches = self.VARIABLE_PATTERN.findall(self._template)
        variables = set()

        for match in matches:
            # Get the root variable (first part before any dot)
            root = match.strip().split(".")[0]
            if root:
                variables.add(root)

        return list(variables)

    @classmethod
    def has_variables(cls, template: str) -> bool:
        """Check if a template contains any variables.

        Args:
            template: The template string to check

        Returns:
            True if template contains {{...}} placeholders
        """
        return bool(cls.VARIABLE_PATTERN.search(template))


def render_prompt(
    prompt: str,
    inputs: dict[str, Any],
    node_outputs: dict[str, Any] | None = None,
) -> str:
    """Render a prompt with both input variables and node outputs.

    Args:
        prompt: The template prompt string
        inputs: Input variables dictionary
        node_outputs: Dictionary mapping node IDs to their outputs

    Returns:
        Rendered prompt string
    """
    # Combine inputs and node outputs
    if node_outputs is None:
        node_outputs = {}

    # Convert node outputs to flat structure
    merged: dict[str, Any] = {**inputs}

    for node_id, output in node_outputs.items():
        if isinstance(output, dict):
            # Add node ID as root
            merged[node_id] = output
            # Also add nested keys
            for key, value in output.items():
                merged[f"{node_id}.{key}"] = value
        else:
            merged[node_id] = output
            merged[f"{node_id}.output"] = output

    return PromptTemplate.render(prompt, merged)


def extract_template_vars(template: str) -> list[str]:
    """Extract all variable names from a template string.

    Args:
        template: The template string

    Returns:
        List of unique variable names
    """
    return PromptTemplate(template).extract_variables()