"""Workflow storage for loading and saving workflow definitions."""

import json
import os
from pathlib import Path
from typing import Any

import yaml

from ai_middleware.models.workflow import WorkflowDefinition


class WorkflowStorage:
    """Storage manager for workflow definitions."""

    def __init__(self, workflows_dir: str | None = None):
        """Initialize the workflow storage.

        Args:
            workflows_dir: Directory to store workflow files. Defaults to 'workflows' in project root.
        """
        if workflows_dir:
            self._workflows_dir = Path(workflows_dir)
        else:
            # Default to 'workflows' directory relative to project root
            self._workflows_dir = Path(__file__).parent.parent.parent.parent / "workflows"

        # Create directory if it doesn't exist
        self._workflows_dir.mkdir(parents=True, exist_ok=True)

    @property
    def workflows_dir(self) -> Path:
        """Get the workflows directory path."""
        return self._workflows_dir

    def load(self, name: str) -> WorkflowDefinition:
        """Load a workflow definition from a file.

        Args:
            name: Workflow name (without extension)

        Returns:
            WorkflowDefinition object

        Raises:
            FileNotFoundError: If workflow file doesn't exist
            ValueError: If workflow definition is invalid
        """
        # Try different extensions
        for ext in [".yaml", ".yml", ".json"]:
            file_path = self._workflows_dir / f"{name}{ext}"
            if file_path.exists():
                return self._load_from_file(file_path)

        raise FileNotFoundError(f"Workflow '{name}' not found in {self._workflows_dir}")

    def _load_from_file(self, file_path: Path) -> WorkflowDefinition:
        """Load a workflow from a file.

        Args:
            file_path: Path to the workflow file

        Returns:
            WorkflowDefinition object
        """
        with open(file_path, "r", encoding="utf-8") as f:
            if file_path.suffix in (".yaml", ".yml"):
                data = yaml.safe_load(f)
            elif file_path.suffix == ".json":
                data = json.load(f)
            else:
                raise ValueError(f"Unsupported file format: {file_path.suffix}")

        return WorkflowDefinition(**data)

    def save(self, workflow: WorkflowDefinition) -> None:
        """Save a workflow definition to a file.

        Args:
            workflow: The workflow definition to save

        Raises:
            ValueError: If workflow is invalid
        """
        # Validate the workflow first
        workflow.model_validate()

        # Determine file format from name or default to YAML
        file_path = self._workflows_dir / f"{workflow.name}.yaml"

        data = workflow.model_dump()

        with open(file_path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)

    def list(self) -> list[str]:
        """List all available workflows.

        Returns:
            List of workflow names (without extension)
        """
        workflows = []

        for ext in [".yaml", ".yml", ".json"]:
            for file_path in self._workflows_dir.glob(f"*{ext}"):
                workflows.append(file_path.stem)

        return sorted(set(workflows))

    def exists(self, name: str) -> bool:
        """Check if a workflow exists.

        Args:
            name: Workflow name to check

        Returns:
            True if workflow exists
        """
        for ext in [".yaml", ".yml", ".json"]:
            if (self._workflows_dir / f"{name}{ext}").exists():
                return True
        return False

    def delete(self, name: str) -> bool:
        """Delete a workflow file.

        Args:
            name: Workflow name to delete

        Returns:
            True if file was deleted, False if it didn't exist
        """
        for ext in [".yaml", ".yml", ".json"]:
            file_path = self._workflows_dir / f"{name}{ext}"
            if file_path.exists():
                file_path.unlink()
                return True
        return False

    def get_path(self, name: str) -> Path | None:
        """Get the full path to a workflow file.

        Args:
            name: Workflow name

        Returns:
            Path to the workflow file, or None if not found
        """
        for ext in [".yaml", ".yml", ".json"]:
            file_path = self._workflows_dir / f"{name}{ext}"
            if file_path.exists():
                return file_path
        return None


def load_workflow(name: str) -> WorkflowDefinition:
    """Convenience function to load a workflow.

    Args:
        name: Workflow name

    Returns:
        WorkflowDefinition object
    """
    storage = WorkflowStorage()
    return storage.load(name)


def save_workflow(workflow: WorkflowDefinition) -> None:
    """Convenience function to save a workflow.

    Args:
        workflow: The workflow to save
    """
    storage = WorkflowStorage()
    storage.save(workflow)


def list_workflows() -> list[str]:
    """Convenience function to list all workflows.

    Returns:
        List of workflow names
    """
    storage = WorkflowStorage()
    return storage.list()