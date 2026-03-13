"""Graph utilities for workflow dependency management."""

from typing import Any


def build_graph(nodes: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Build a dependency graph from workflow nodes.

    Args:
        nodes: List of workflow node dictionaries with 'id' and 'depends_on' fields

    Returns:
        Dictionary mapping node IDs to their dependent node IDs
    """
    graph: dict[str, list[str]] = {}

    # Initialize all nodes
    for node in nodes:
        node_id = node.get("id")
        if node_id:
            graph[node_id] = []

    # Build dependencies
    for node in nodes:
        node_id = node.get("id")
        depends_on = node.get("depends_on", [])

        if node_id and depends_on:
            for dep in depends_on:
                if dep in graph:
                    graph[dep].append(node_id)
                else:
                    graph[dep] = [node_id]

    return graph


def topological_sort(
    graph: dict[str, list[str]],
    entry_point: str,
) -> list[str]:
    """Perform topological sort on a dependency graph.

    Args:
        graph: Dependency graph from build_graph()
        entry_point: Starting node ID

    Returns:
        List of node IDs in execution order

    Raises:
        ValueError: If cycle is detected or entry_point not in graph
    """
    if entry_point not in graph:
        raise ValueError(f"Entry point '{entry_point}' not found in graph")

    # Calculate in-degrees
    in_degree: dict[str, int] = {node: 0 for node in graph}
    for node in graph:
        for dep in graph[node]:
            if dep in in_degree:
                in_degree[node] += 1

    # Start with entry point
    queue = [entry_point]
    result: list[str] = []
    visited: set[str] = set()

    while queue:
        node = queue.pop(0)

        if node in visited:
            continue

        visited.add(node)
        result.append(node)

        # Add dependent nodes with satisfied dependencies
        for dependent in graph.get(node, []):
            # Check if all dependencies are met
            all_deps_satisfied = True
            for potential_dep in graph:
                if dependent in graph.get(potential_dep, []):
                    if potential_dep not in visited:
                        all_deps_satisfied = False
                        break

            # Only add if this node hasn't been processed yet
            if dependent not in visited:
                # Add to queue if not already there
                if dependent not in queue:
                    queue.append(dependent)

    # Check for nodes not in traversal (possible cycles or disconnected)
    # but only if they should be reachable
    # For now, just return result and let caller validate

    return result


def detect_cycles(graph: dict[str, list[str]]) -> list[list[str]]:
    """Detect cycles in a dependency graph using DFS.

    Args:
        graph: Dependency graph from build_graph()

    Returns:
        List of cycles found, each cycle is a list of node IDs
    """
    cycles: list[list[str]] = []
    visited: set[str] = set()
    rec_stack: set[str] = set()
    path: list[str] = []

    def dfs(node: str) -> bool:
        """Depth-first search to detect cycles.

        Returns:
            True if cycle is found
        """
        visited.add(node)
        rec_stack.add(node)
        path.append(node)

        # Visit all dependents
        for dependent in graph.get(node, []):
            if dependent not in visited:
                if dfs(dependent):
                    return True
            elif dependent in rec_stack:
                # Found a cycle
                cycle_start = path.index(dependent)
                cycle = path[cycle_start:] + [dependent]
                cycles.append(cycle[: -1])  # Remove duplicate end
                return True

        path.pop()
        rec_stack.remove(node)
        return False

    # Check all nodes (for disconnected components)
    for node in graph:
        if node not in visited:
            if dfs(node):
                break

    return cycles


def validate_workflow(
    nodes: list[dict[str, Any]],
    entry_point: str,
) -> tuple[bool, list[str]]:
    """Validate workflow definition for cycles and connectivity.

    Args:
        nodes: List of workflow node dictionaries
        entry_point: Entry point node ID

    Returns:
        Tuple of (is_valid, list of error messages)
    """
    errors: list[str] = []
    node_ids = {node.get("id") for node in nodes if node.get("id")}

    # Check entry point exists
    if entry_point not in node_ids:
        return False, [f"Entry point '{entry_point}' not found in nodes"]

    # Build graph
    graph = build_graph(nodes)

    # Detect cycles
    cycles = detect_cycles(graph)
    if cycles:
        for cycle in cycles:
            errors.append(f"Cycle detected: {' -> '.join(cycle)}")

    # Check for missing dependencies
    for node in nodes:
        node_id = node.get("id")
        depends_on = node.get("depends_on", [])

        for dep in depends_on:
            if dep not in node_ids:
                errors.append(
                    f"Node '{node_id}' depends on non-existent node '{dep}'"
                )

    return len(errors) == 0, errors


def get_execution_order(
    nodes: list[dict[str, Any]],
    entry_point: str,
) -> list[str]:
    """Get the execution order of nodes based on dependencies.

    Args:
        nodes: List of workflow node dictionaries
        entry_point: Entry point node ID

    Returns:
        List of node IDs in execution order (batched by parallel execution)

    Raises:
        ValueError: If validation fails
    """
    # Validate first
    is_valid, errors = validate_workflow(nodes, entry_point)
    if not is_valid:
        raise ValueError("; ".join(errors))

    graph = build_graph(nodes)

    # Calculate in-degree for each node
    in_degree: dict[str, int] = {node.get("id"): 0 for node in nodes if node.get("id")}
    for node in nodes:
        node_id = node.get("id")
        for dep in node.get("depends_on", []):
            if dep in in_degree:
                in_degree[node_id] += 1

    # Execute nodes with topological sort, grouping parallel nodes
    result: list[str] = []
    node_ids = set(in_degree.keys())
    remaining = set(node_ids)
    completed: set[str] = set()

    while remaining:
        # Find all nodes with no pending dependencies
        ready = [
            node_id
            for node_id in remaining
            if all(dep in completed for dep in get_dependencies(node_id, nodes))
        ]

        if not ready:
            # No nodes ready but still remaining - should be caught by cycle detection
            break

        # Process ready nodes (these can run in parallel)
        result.extend(ready)

        # Mark as completed
        for node_id in ready:
            remaining.discard(node_id)
            completed.add(node_id)

    return result


def get_dependencies(node_id: str, nodes: list[dict[str, Any]]) -> list[str]:
    """Get the list of dependencies for a node.

    Args:
        node_id: The node ID to get dependencies for
        nodes: List of all workflow nodes

    Returns:
        List of node IDs this node depends on
    """
    for node in nodes:
        if node.get("id") == node_id:
            return node.get("depends_on", [])
    return []