"""
Act 1: Circuit Explorer - Breadth-First Search (BFS) and Depth-First Search (DFS).
Implements Section 5.1 of the specification.
Includes operation counters for Experiment 1 and visualizations.
"""

from collections import deque
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, field
from src.core.graph import TrackGraph
from src.core.models import Edge, VertexType, EdgeStatus


@dataclass
class SearchStats:
    visited_vertices: int = 0
    examined_edges: int = 0
    path: List[int] = field(default_factory=list)
    edge_count: int = 0
    found: bool = False
    runtime_ms: float = 0.0


def bfs_shortest_path(graph: TrackGraph, start_id: int, goal_id: int) -> SearchStats:
    """
    Finds a path with minimum number of edges in the unweighted graph using BFS.
    Guarantees minimum edge-count path, NOT necessarily minimum distance or cost.
    Complexity: O(V + E) time, O(V) auxiliary space.
    """
    stats = SearchStats()
    if start_id not in graph.vertices or goal_id not in graph.vertices:
        return stats

    if start_id == goal_id:
        stats.visited_vertices = 1
        stats.path = [start_id]
        stats.found = True
        return stats

    visited: Set[int] = {start_id}
    queue = deque([start_id])
    parent: Dict[int, int] = {}

    while queue:
        u = queue.popleft()
        stats.visited_vertices += 1

        if u == goal_id:
            stats.found = True
            break

        for v, edge in graph.get_outgoing_edges(u, include_blocked=False):
            stats.examined_edges += 1
            if v not in visited:
                visited.add(v)
                parent[v] = u
                queue.append(v)

    if stats.found:
        # Reconstruct path
        curr = goal_id
        path = []
        while curr is not None:
            path.append(curr)
            curr = parent.get(curr)
        path.reverse()
        stats.path = path
        stats.edge_count = len(path) - 1

    return stats


def bfs_reachable_checkpoints(graph: TrackGraph, start_id: int) -> Tuple[List[int], List[int]]:
    """
    Returns (reachable_checkpoint_ids, unreachable_checkpoint_ids)
    starting from start_id, taking current blocked edges into account.
    """
    if start_id not in graph.vertices:
        all_cps = [v.id for v in graph.get_checkpoints_in_order()]
        return [], all_cps

    visited: Set[int] = {start_id}
    queue = deque([start_id])

    while queue:
        u = queue.popleft()
        for v, _ in graph.get_outgoing_edges(u, include_blocked=False):
            if v not in visited:
                visited.add(v)
                queue.append(v)

    reachable = []
    unreachable = []
    for cp in graph.get_checkpoints_in_order():
        if cp.id in visited:
            reachable.append(cp.id)
        else:
            unreachable.append(cp.id)

    return reachable, unreachable


def dfs_cycle_detection(graph: TrackGraph) -> Tuple[bool, List[List[int]]]:
    """
    Detects cycles in the graph using three-color DFS (0: White, 1: Gray, 2: Black).
    Returns (has_cycle, list_of_cycles).
    Complexity: O(V + E) time, O(V) auxiliary space.
    """
    # 0 = unvisited, 1 = visiting (on call stack), 2 = visited
    state: Dict[int, int] = {v: 0 for v in graph.vertices}
    parent: Dict[int, int] = {}
    cycles: List[List[int]] = []

    def dfs_visit(u: int):
        state[u] = 1
        for v, edge in graph.get_outgoing_edges(u, include_blocked=False):
            if not edge.directed and parent.get(u) == v:
                # Do not count immediate trivial reverse traversal on undirected edge as cycle
                continue

            if state[v] == 1:
                # Cycle found! Reconstruct cycle path
                cycle = [v, u]
                curr = u
                while curr != v and curr in parent:
                    curr = parent[curr]
                    cycle.append(curr)
                cycles.append(cycle)
            elif state[v] == 0:
                parent[v] = u
                dfs_visit(v)
        state[u] = 2

    for v in graph.vertices:
        if state[v] == 0:
            dfs_visit(v)

    return len(cycles) > 0, cycles


def dfs_find_dead_ends(graph: TrackGraph, finish_id: int) -> List[int]:
    """
    Defines a dead end as a non-mandatory vertex from which the finish cannot be reached
    without reversing.
    Uses reverse graph traversal from the finish vertex to find all vertices
    that CAN reach the finish. Any non-checkpoint vertex that cannot reach finish is a dead end.
    """
    if finish_id not in graph.vertices:
        return []

    # Run reverse reachability from finish
    can_reach_finish: Set[int] = {finish_id}
    queue = deque([finish_id])

    while queue:
        u = queue.popleft()
        # Use incoming edges (from rev_adj or undirected in adj)
        for e in graph.rev_adj.get(u, []):
            if e.status == EdgeStatus.BLOCKED:
                continue
            origin = e.from_node if e.to_node == u else e.to_node
            if origin not in can_reach_finish:
                can_reach_finish.add(origin)
                queue.append(origin)

    dead_ends: List[int] = []
    for v_id, vertex in graph.vertices.items():
        if vertex.type in (VertexType.CHECKPOINT, VertexType.START, VertexType.FINISH):
            continue
        if v_id not in can_reach_finish:
            dead_ends.append(v_id)

    return dead_ends


def dfs_bounded_simple_paths(graph: TrackGraph, 
                             start_id: int, 
                             goal_id: int, 
                             max_paths: int = 5, 
                             max_depth: int = 25) -> List[List[int]]:
    """
    Enumerates up to max_paths simple paths using backtracking DFS with a depth limit.
    Avoids worst-case exponential explosion as instructed in Section 5.1.
    """
    paths: List[List[int]] = []
    visited: Set[int] = set()

    def dfs(curr: int, current_path: List[int]):
        if len(paths) >= max_paths or len(current_path) > max_depth:
            return
        if curr == goal_id:
            paths.append(list(current_path))
            return

        visited.add(curr)
        for nxt, _ in graph.get_outgoing_edges(curr, include_blocked=False):
            if nxt not in visited:
                current_path.append(nxt)
                dfs(nxt, current_path)
                current_path.pop()
        visited.remove(curr)

    if start_id in graph.vertices and goal_id in graph.vertices:
        dfs(start_id, [start_id])

    return paths
