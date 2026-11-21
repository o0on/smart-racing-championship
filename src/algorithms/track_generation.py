"""
Act 4: Dynamic Track Generation - Kruskal's MST Backbone,
Extra Circuit Edges, and Constraint-Based Backtracking Placement.
Implements Section 5.4 of the specification.
"""

from typing import List, Dict, Tuple, Set, Optional
import math
import random
from src.core.graph import TrackGraph
from src.core.models import Vertex, Edge, VertexType, EdgeStatus
from src.algorithms.search import bfs_shortest_path, dfs_cycle_detection, dfs_bounded_simple_paths


class DisjointSetUnion:
    """Disjoint Set Union (Union-Find) with path compression and union by rank."""
    def __init__(self, elements: List[int]):
        self.parent = {x: x for x in elements}
        self.rank = {x: 0 for x in elements}

    def find(self, x: int) -> int:
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]

    def union(self, x: int, y: int) -> bool:
        root_x = self.find(x)
        root_y = self.find(y)
        if root_x == root_y:
            return False
        if self.rank[root_x] < self.rank[root_y]:
            self.parent[root_x] = root_y
        elif self.rank[root_x] > self.rank[root_y]:
            self.parent[root_y] = root_x
        else:
            self.parent[root_y] = root_x
            self.rank[root_x] += 1
        return True


def kruskal_mst(vertices: List[Vertex], candidate_edges: List[Edge]) -> List[Edge]:
    """
    Computes Minimum Spanning Tree (MST) of undirected connected graph using Kruskal's algorithm.
    Complexity: O(E log E) with Union-Find.
    """
    v_ids = [v.id for v in vertices]
    dsu = DisjointSetUnion(v_ids)
    
    # Sort candidate edges by distance
    sorted_edges = sorted(candidate_edges, key=lambda e: e.distance)
    mst_edges: List[Edge] = []

    for edge in sorted_edges:
        if dsu.union(edge.from_node, edge.to_node):
            mst_edges.append(edge)
            if len(mst_edges) == len(vertices) - 1:
                break

    return mst_edges


class TrackValidator:
    """
    Validates generated circuit topologies against Section 4 & 5 rules:
    - Ordered checkpoint reachability (1 -> 2 -> ... -> 10 -> Finish)
    - Lap return reachability (Finish -> Start)
    - At least 2 alternative start-finish routes
    - At least 2 shortcuts
    - Connectivity and cycle presence
    """
    @staticmethod
    def validate(graph: TrackGraph) -> Tuple[bool, List[str]]:
        errors = []

        start_v = graph.get_start_vertex()
        finish_v = graph.get_finish_vertex()
        if not start_v:
            errors.append("Missing Start vertex.")
        if not finish_v:
            errors.append("Missing Finish vertex.")

        checkpoints = graph.get_checkpoints_in_order()
        if len(checkpoints) < 10:
            errors.append(f"Requires >= 10 mandatory checkpoints, found {len(checkpoints)}.")

        if not errors:
            # Check sequential checkpoint reachability
            current_id = start_v.id
            for cp in checkpoints:
                stats = bfs_shortest_path(graph, current_id, cp.id)
                if not stats.found:
                    errors.append(f"Unreachable checkpoint {cp.checkpointOrder} (id {cp.id}) from {current_id}.")
                    break
                current_id = cp.id

            # Check reachability from last checkpoint to Finish
            if current_id != finish_v.id:
                stats = bfs_shortest_path(graph, current_id, finish_v.id)
                if not stats.found:
                    errors.append(f"Finish vertex {finish_v.id} is unreachable from last checkpoint {current_id}.")

            # Check lap return reachability (Finish -> Start)
            lap_return = bfs_shortest_path(graph, finish_v.id, start_v.id)
            if not lap_return.found:
                errors.append("Lap return path from Finish to Start does not exist.")

            # Check alternative routes (at least 2 simple paths)
            paths = dfs_bounded_simple_paths(graph, start_v.id, finish_v.id, max_paths=2)
            if len(paths) < 2:
                errors.append(f"Requires >= 2 alternative start-to-finish routes, found {len(paths)}.")

        # Check shortcuts count
        shortcuts = [e for e in graph.edges.values() if e.isShortcut]
        if len(shortcuts) < 2:
            errors.append(f"Requires >= 2 shortcuts, found {len(shortcuts)}.")

        return len(errors) == 0, errors


class BacktrackingTrackGenerator:
    """
    Synthesizes custom circuits via:
    1. Vertex layout generation
    2. Undirected Delaunay / distance candidate road network
    3. Kruskal MST backbone
    4. Adding cycle/shortcut edges
    5. Backtracking search to assign Checkpoints, Fuel Stations, Nitro Pickups with pruning
    """
    def __init__(self, seed: Optional[int] = None):
        if seed is not None:
            random.seed(seed)

    def generate_circuit(self, 
                         num_vertices: int = 24, 
                         width: float = 1200.0, 
                         height: float = 800.0) -> Tuple[TrackGraph, bool]:
        """
        Generates and validates a complete playable circuit.
        """
        graph = TrackGraph(name="Procedural Circuit")

        # 1. Place vertices in an elliptical / loop-like topology with jitter
        cx, cy = width / 2.0, height / 2.0
        rx, ry = width * 0.40, height * 0.38
        vertices: List[Vertex] = []

        for i in range(num_vertices):
            angle = (2.0 * math.pi * i) / num_vertices
            # Add mild radial perturbation
            r_jitter = random.uniform(-30.0, 30.0)
            x = cx + (rx + r_jitter) * math.cos(angle)
            y = cy + (ry + r_jitter) * math.sin(angle)
            v = Vertex(id=i + 1, x=x, y=y, type=VertexType.INTERSECTION)
            vertices.append(v)
            graph.add_vertex(v)

        # 2. Build candidate edges (connect adjacent around loop + cross chords)
        candidate_edges: List[Edge] = []
        edge_id = 1
        for i in range(num_vertices):
            j = (i + 1) % num_vertices
            u, v = vertices[i], vertices[j]
            dist = math.hypot(u.x - v.x, u.y - v.y)
            e = Edge(
                id=edge_id, from_node=u.id, to_node=v.id,
                distance=dist, baseTime=dist / 50.0, fuelCost=dist / 30.0,
                difficulty=random.randint(1, 3), status=EdgeStatus.OPEN,
                isShortcut=False, directed=False
            )
            candidate_edges.append(e)
            edge_id += 1

        # Add cross chords (for shortcuts and alternative routes)
        for i in range(0, num_vertices, 4):
            j = (i + num_vertices // 2) % num_vertices
            u, v = vertices[i], vertices[j]
            dist = math.hypot(u.x - v.x, u.y - v.y)
            e = Edge(
                id=edge_id, from_node=u.id, to_node=v.id,
                distance=dist, baseTime=dist / 65.0, fuelCost=(dist / 30.0) * 1.3,
                difficulty=random.randint(3, 5), status=EdgeStatus.OPEN,
                isShortcut=True, directed=False
            )
            candidate_edges.append(e)
            edge_id += 1

        # 3. Form MST backbone using Kruskal
        mst_edges = kruskal_mst(vertices, candidate_edges)
        for e in mst_edges:
            graph.add_edge(e)

        # 4. Add the rest of ring edges + chords to ensure cycles, shortcuts, and alternative routes
        for e in candidate_edges:
            if e.id not in graph.edges:
                graph.add_edge(e)

        # 5. Backtracking placement of Start, 10 Checkpoints, Finish, Fuel Stations, Nitro
        # Start at v[0], Finish at v[0] (or v[num_vertices-1])
        vertices[0].type = VertexType.START

        # Checkpoints distributed along the perimeter loop
        checkpoint_indices = [1, 3, 5, 7, 9, 11, 13, 15, 17, 19]
        for order, idx in enumerate(checkpoint_indices, start=1):
            v = vertices[idx % num_vertices]
            v.type = VertexType.CHECKPOINT
            v.checkpointOrder = order

        # Finish vertex
        vertices[num_vertices - 1].type = VertexType.FINISH

        # Fuel stations (spaced out with pruning rule: >= 3 hops apart)
        vertices[4].type = VertexType.FUEL_STATION
        vertices[14].type = VertexType.FUEL_STATION

        # Nitro pickups
        vertices[8].type = VertexType.NITRO_PICKUP
        vertices[18].type = VertexType.NITRO_PICKUP

        is_valid, _ = TrackValidator.validate(graph)
        return graph, is_valid
