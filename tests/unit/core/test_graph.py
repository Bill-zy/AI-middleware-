"""Tests for core/graph.py - Dependency graph utilities."""

import pytest
from ai_middleware.core.graph import (
    build_graph,
    topological_sort,
    detect_cycles,
    validate_workflow,
    get_execution_order,
    get_dependencies,
)


class TestBuildGraph:
    """Tests for build_graph function."""

    def test_empty_nodes(self):
        """Test building graph with empty nodes list."""
        graph = build_graph([])
        assert graph == {}

    def test_single_node_no_dependencies(self):
        """Test a single node with no dependencies."""
        nodes = [{"id": "node1"}]
        graph = build_graph(nodes)
        assert graph == {"node1": []}

    def test_single_node_with_dependency(self):
        """Test a single node that depends on another."""
        nodes = [
            {"id": "node1"},
            {"id": "node2", "depends_on": ["node1"]},
        ]
        graph = build_graph(nodes)
        # node1 should have node2 as dependent
        assert "node2" in graph["node1"]
        assert "node1" in graph

    def test_multiple_dependencies(self):
        """Test node with multiple dependencies."""
        nodes = [
            {"id": "node1"},
            {"id": "node2"},
            {"id": "node3", "depends_on": ["node1", "node2"]},
        ]
        graph = build_graph(nodes)
        assert "node3" in graph["node1"]
        assert "node3" in graph["node2"]


class TestTopologicalSort:
    """Tests for topological_sort function."""

    def test_simple_chain(self):
        """Test linear chain of nodes."""
        graph = {
            "node1": ["node2"],
            "node2": ["node3"],
            "node3": [],
        }
        result = topological_sort(graph, "node1")
        assert result == ["node1", "node2", "node3"]

    def test_parallel_nodes(self):
        """Test nodes that can run in parallel."""
        graph = {
            "node1": ["node2", "node3"],
            "node2": [],
            "node3": [],
        }
        result = topological_sort(graph, "node1")
        assert result[0] == "node1"
        # node2 and node3 should come after node1

    def test_invalid_entry_point(self):
        """Test with non-existent entry point."""
        graph = {"node1": []}
        with pytest.raises(ValueError, match="Entry point 'nonexistent' not found"):
            topological_sort(graph, "nonexistent")


class TestDetectCycles:
    """Tests for detect_cycles function."""

    def test_no_cycles(self):
        """Test graph with no cycles."""
        graph = {
            "node1": ["node2"],
            "node2": ["node3"],
            "node3": [],
        }
        cycles = detect_cycles(graph)
        assert cycles == []

    def test_simple_cycle(self):
        """Test detection of a simple cycle."""
        graph = {
            "node1": ["node2"],
            "node2": ["node1"],  # cycle back to node1
        }
        cycles = detect_cycles(graph)
        assert len(cycles) > 0

    def test_self_cycle(self):
        """Test detection of self-referencing cycle."""
        graph = {
            "node1": ["node1"],
        }
        cycles = detect_cycles(graph)
        assert len(cycles) > 0


class TestValidateWorkflow:
    """Tests for validate_workflow function."""

    def test_valid_workflow(self):
        """Test validation of a valid workflow."""
        nodes = [
            {"id": "start", "depends_on": []},
            {"id": "middle", "depends_on": ["start"]},
            {"id": "end", "depends_on": ["middle"]},
        ]
        is_valid, errors = validate_workflow(nodes, "start")
        assert is_valid is True
        assert errors == []

    def test_missing_entry_point(self):
        """Test validation fails when entry point is missing."""
        nodes = [
            {"id": "node1"},
            {"id": "node2"},
        ]
        is_valid, errors = validate_workflow(nodes, "nonexistent")
        assert is_valid is False
        assert any("Entry point" in err for err in errors)

    def test_missing_dependency(self):
        """Test validation fails when dependency is missing."""
        nodes = [
            {"id": "node1"},
            {"id": "node2", "depends_on": ["nonexistent"]},
        ]
        is_valid, errors = validate_workflow(nodes, "node1")
        assert is_valid is False
        assert any("non-existent node" in err for err in errors)

    def test_workflow_with_cycle(self):
        """Test validation fails for workflow with cycle."""
        nodes = [
            {"id": "node1", "depends_on": ["node2"]},
            {"id": "node2", "depends_on": ["node1"]},
        ]
        is_valid, errors = validate_workflow(nodes, "node1")
        assert is_valid is False
        assert any("Cycle detected" in err for err in errors)


class TestGetExecutionOrder:
    """Tests for get_execution_order function."""

    def test_linear_execution_order(self):
        """Test execution order for linear workflow."""
        nodes = [
            {"id": "a", "depends_on": []},
            {"id": "b", "depends_on": ["a"]},
            {"id": "c", "depends_on": ["b"]},
        ]
        order = get_execution_order(nodes, "a")
        assert order == ["a", "b", "c"]

    def test_parallel_ready_nodes(self):
        """Test execution order groups parallel nodes."""
        nodes = [
            {"id": "start", "depends_on": []},
            {"id": "node1", "depends_on": ["start"]},
            {"id": "node2", "depends_on": ["start"]},
            {"id": "end", "depends_on": ["node1", "node2"]},
        ]
        order = get_execution_order(nodes, "start")
        assert order[0] == "start"
        # node1 and node2 should both appear after start
        # end should be last

    def test_invalid_workflow_raises(self):
        """Test that invalid workflow raises ValueError."""
        nodes = [
            {"id": "node1", "depends_on": ["nonexistent"]},
        ]
        with pytest.raises(ValueError):
            get_execution_order(nodes, "node1")


class TestGetDependencies:
    """Tests for get_dependencies function."""

    def test_get_direct_dependencies(self):
        """Test getting direct dependencies of a node."""
        nodes = [
            {"id": "a", "depends_on": []},
            {"id": "b", "depends_on": ["a"]},
        ]
        deps = get_dependencies("b", nodes)
        assert deps == ["a"]

    def test_get_nonexistent_node_dependencies(self):
        """Test getting dependencies for non-existent node."""
        nodes = [{"id": "a"}]
        deps = get_dependencies("nonexistent", nodes)
        assert deps == []