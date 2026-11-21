"""
Act 2: Route Optimization - Dijkstra and A* Algorithms.
Implements Section 5.2 of the specification.
Includes exact operation counters for Experiment 2 and checkpoint-aware routing.
"""

from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass, field
import time
from src.core.graph import TrackGraph
from src.core.models import Edge, Vertex
from src.core.cost import CostWeights, calculate_edge_cost, get_min_cost_per_distance
from src.core.min_heap import BinaryMinHeap


@dataclass
class RoutingStats:
    algorithm: str
    expanded_vertices: int = 0
    relaxed_edges: int = 0
    heap_operations: int = 0
    final_path_cost: float = float('inf')
    total_distance: float = 0.0
    total_time: float = 0.0
    total_fuel: float = 0.0
    path: List[int] = field(default_factory=list)
    edge_ids: List[int] = field(default_factory=list)
    runtime_ms: float = 0.0
    found: bool = False


def dijkstra_search(graph: TrackGraph, 
                    start_id: int, 
                    goal_id: int, 
                    weights: CostWeights) -> RoutingStats:
    """
    Computes optimal route between start_id and goal_id using Dijkstra's Algorithm
    on non-negative scalar edge costs.
    Complexity: O((V + E) log V).
    """
    t0 = time.perf_counter()
    stats = RoutingStats(algorithm="Dijkstra")

    if start_id not in graph.vertices or goal_id not in graph.vertices:
        stats.runtime_ms = (time.perf_counter() - t0) * 1000.0
        return stats

    if start_id == goal_id:
        stats.found = True
        stats.final_path_cost = 0.0
        stats.path = [start_id]
        stats.runtime_ms = (time.perf_counter() - t0) * 1000.0
        return stats

    dist: Dict[int, float] = {start_id: 0.0}
    parent_node: Dict[int, int] = {}
    parent_edge: Dict[int, Edge] = {}
    visited: Set[int] = set()

    # Heap elements: (g_cost, vertex_id)
    heap = BinaryMinHeap[Tuple[float, int]](key=lambda x: x[0])
    heap.insert((0.0, start_id))
    stats.heap_operations += 1

    while not heap.is_empty():
        curr_cost, u = heap.extract_min()
        stats.heap_operations += 1

        if u in visited:
            continue
        visited.add(u)
        stats.expanded_vertices += 1

        if u == goal_id:
            stats.found = True
            break

        for v, edge in graph.get_outgoing_edges(u, include_blocked=False):
            edge_c = calculate_edge_cost(edge, weights)
            new_cost = curr_cost + edge_c
            stats.relaxed_edges += 1

            if new_cost < dist.get(v, float('inf')):
                dist[v] = new_cost
                parent_node[v] = u
                parent_edge[v] = edge
                heap.insert((new_cost, v))
                stats.heap_operations += 1

    if stats.found:
        stats.final_path_cost = dist[goal_id]
        # Reconstruct path and metrics
        curr = goal_id
        path = []
        edge_ids = []
        while curr != start_id:
            path.append(curr)
            edge = parent_edge[curr]
            edge_ids.append(edge.id)
            stats.total_distance += edge.distance
            stats.total_time += edge.effective_time
            stats.total_fuel += edge.fuelCost * (1.0 + 0.1 * (edge.effective_difficulty - 1))
            curr = parent_node[curr]
        path.append(start_id)
        path.reverse()
        edge_ids.reverse()
        stats.path = path
        stats.edge_ids = edge_ids

    stats.runtime_ms = (time.perf_counter() - t0) * 1000.0
    return stats


def astar_search(graph: TrackGraph, 
                 start_id: int, 
                 goal_id: int, 
                 weights: CostWeights) -> RoutingStats:
    """
    Computes optimal route between start_id and goal_id using A* Search.
    Uses an admissible and consistent Euclidean distance lower-bound heuristic.
    """
    t0 = time.perf_counter()
    stats = RoutingStats(algorithm="A*")

    if start_id not in graph.vertices or goal_id not in graph.vertices:
        stats.runtime_ms = (time.perf_counter() - t0) * 1000.0
        return stats

    if start_id == goal_id:
        stats.found = True
        stats.final_path_cost = 0.0
        stats.path = [start_id]
        stats.runtime_ms = (time.perf_counter() - t0) * 1000.0
        return stats

    goal_v = graph.vertices[goal_id]
    min_ratio = get_min_cost_per_distance(list(graph.edges.values()), weights)

    def heuristic(u_id: int) -> float:
        # Admissible lower bound: Euclidean straight-line distance * min_cost_per_distance
        dist_euclid = graph.euclidean_distance(u_id, goal_id)
        return dist_euclid * min_ratio

    g_score: Dict[int, float] = {start_id: 0.0}
    parent_node: Dict[int, int] = {}
    parent_edge: Dict[int, Edge] = {}
    closed_set: Set[int] = set()

    # Heap elements: (f_score, g_score, vertex_id)
    heap = BinaryMinHeap[Tuple[float, float, int]](key=lambda x: (x[0], x[1]))
    heap.insert((heuristic(start_id), 0.0, start_id))
    stats.heap_operations += 1

    while not heap.is_empty():
        f_cost, g_cost, u = heap.extract_min()
        stats.heap_operations += 1

        if u in closed_set:
            continue
        closed_set.add(u)
        stats.expanded_vertices += 1

        if u == goal_id:
            stats.found = True
            break

        for v, edge in graph.get_outgoing_edges(u, include_blocked=False):
            if v in closed_set:
                continue

            edge_c = calculate_edge_cost(edge, weights)
            tentative_g = g_cost + edge_c
            stats.relaxed_edges += 1

            if tentative_g < g_score.get(v, float('inf')):
                g_score[v] = tentative_g
                parent_node[v] = u
                parent_edge[v] = edge
                f_v = tentative_g + heuristic(v)
                heap.insert((f_v, tentative_g, v))
                stats.heap_operations += 1

    if stats.found:
        stats.final_path_cost = g_score[goal_id]
        curr = goal_id
        path = []
        edge_ids = []
        while curr != start_id:
            path.append(curr)
            edge = parent_edge[curr]
            edge_ids.append(edge.id)
            stats.total_distance += edge.distance
            stats.total_time += edge.effective_time
            stats.total_fuel += edge.fuelCost * (1.0 + 0.1 * (edge.effective_difficulty - 1))
            curr = parent_node[curr]
        path.append(start_id)
        path.reverse()
        edge_ids.reverse()
        stats.path = path
        stats.edge_ids = edge_ids

    stats.runtime_ms = (time.perf_counter() - t0) * 1000.0
    return stats


def plan_checkpoint_route(graph: TrackGraph, 
                          current_vertex: int, 
                          next_checkpoint_order: int, 
                          weights: CostWeights, 
                          algorithm: str = "A*") -> RoutingStats:
    """
    Implements Checkpoint-Aware Routing (Section 5.2):
    Preserves checkpoint order by routing sequentially through upcoming mandatory checkpoints
    and then to the Finish vertex.
    """
    search_fn = astar_search if algorithm == "A*" else dijkstra_search
    checkpoints = graph.get_checkpoints_in_order()
    remaining_cps = [cp for cp in checkpoints if cp.checkpointOrder >= next_checkpoint_order]
    finish_v = graph.get_finish_vertex()

    waypoint_targets = [cp.id for cp in remaining_cps]
    if finish_v:
        waypoint_targets.append(finish_v.id)

    aggregate = RoutingStats(algorithm=algorithm, final_path_cost=0.0)
    curr_start = current_vertex

    full_path: List[int] = [curr_start]
    full_edges: List[int] = []

    for target in waypoint_targets:
        if curr_start == target:
            continue
        leg_stats = search_fn(graph, curr_start, target, weights)
        aggregate.expanded_vertices += leg_stats.expanded_vertices
        aggregate.relaxed_edges += leg_stats.relaxed_edges
        aggregate.heap_operations += leg_stats.heap_operations
        aggregate.runtime_ms += leg_stats.runtime_ms

        if not leg_stats.found:
            aggregate.found = False
            return aggregate

        aggregate.final_path_cost += leg_stats.final_path_cost
        aggregate.total_distance += leg_stats.total_distance
        aggregate.total_time += leg_stats.total_time
        aggregate.total_fuel += leg_stats.total_fuel

        # Stitch path (avoid duplicating junction vertex)
        full_path.extend(leg_stats.path[1:])
        full_edges.extend(leg_stats.edge_ids)
        curr_start = target

    aggregate.path = full_path
    aggregate.edge_ids = full_edges
    aggregate.found = True
    return aggregate
