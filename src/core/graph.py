"""
Track graph implementation using Adjacency Lists O(V+E).
Supports dynamic edge status updates (open/blocked/restricted),
service vertex activation/deactivation, and neighbor traversability queries.
"""

from typing import Dict, List, Optional, Tuple, Set
import math
from src.core.models import Vertex, Edge, VertexType, EdgeStatus


class TrackGraph:
    def __init__(self, name: str = "Circuit"):
        self.name: str = name
        self.vertices: Dict[int, Vertex] = {}
        self.edges: Dict[int, Edge] = {}
        # Adjacency list: vertex_id -> list of outgoing Edge objects
        self.adj: Dict[int, List[Edge]] = {}
        # Reverse adjacency list (for directed reachability / dead end analysis)
        self.rev_adj: Dict[int, List[Edge]] = {}

    def add_vertex(self, vertex: Vertex) -> None:
        self.vertices[vertex.id] = vertex
        if vertex.id not in self.adj:
            self.adj[vertex.id] = []
        if vertex.id not in self.rev_adj:
            self.rev_adj[vertex.id] = []

    def add_edge(self, edge: Edge) -> None:
        self.edges[edge.id] = edge
        if edge.from_node not in self.adj:
            self.adj[edge.from_node] = []
        if edge.to_node not in self.rev_adj:
            self.rev_adj[edge.to_node] = []

        self.adj[edge.from_node].append(edge)
        self.rev_adj[edge.to_node].append(edge)

        # If undirected, create or add reverse edge traversal capability
        if not edge.directed:
            # For adjacency listing, we can treat the same edge as traversable both ways
            # or record reverse orientation pointing to the same edge ID.
            # To preserve edge ID referencing, we keep a reverse edge or list it in adj[to_node]
            if edge.to_node not in self.adj:
                self.adj[edge.to_node] = []
            if edge.from_node not in self.rev_adj:
                self.rev_adj[edge.from_node] = []
            self.adj[edge.to_node].append(edge)
            self.rev_adj[edge.from_node].append(edge)

    def get_vertex(self, vertex_id: int) -> Optional[Vertex]:
        return self.vertices.get(vertex_id)

    def get_edge(self, edge_id: int) -> Optional[Edge]:
        return self.edges.get(edge_id)

    def get_outgoing_edges(self, u: int, include_blocked: bool = False) -> List[Tuple[int, Edge]]:
        """
        Returns list of tuples (neighbor_v, edge) originating from u.
        If include_blocked is False, blocked edges are excluded.
        """
        result = []
        for e in self.adj.get(u, []):
            if not include_blocked and e.status == EdgeStatus.BLOCKED:
                continue
            
            # Determine target neighbor
            if e.from_node == u:
                v = e.to_node
            elif not e.directed and e.to_node == u:
                v = e.from_node
            else:
                continue
            
            result.append((v, e))
        return result

    def set_edge_status(self, edge_id: int, status: EdgeStatus) -> bool:
        if edge_id in self.edges:
            self.edges[edge_id].status = status
            return True
        return False

    def block_edge(self, edge_id: int) -> bool:
        return self.set_edge_status(edge_id, EdgeStatus.BLOCKED)

    def unblock_edge(self, edge_id: int) -> bool:
        return self.set_edge_status(edge_id, EdgeStatus.OPEN)

    def set_vertex_active(self, vertex_id: int, active: bool) -> bool:
        if vertex_id in self.vertices:
            self.vertices[vertex_id].active = active
            return True
        return False

    def get_checkpoints_in_order(self) -> List[Vertex]:
        """Returns mandatory checkpoints sorted by checkpointOrder."""
        cps = [v for v in self.vertices.values() 
               if v.type == VertexType.CHECKPOINT and v.checkpointOrder is not None]
        cps.sort(key=lambda v: v.checkpointOrder)
        return cps

    def get_start_vertex(self) -> Optional[Vertex]:
        for v in self.vertices.values():
            if v.type == VertexType.START:
                return v
        return None

    def get_finish_vertex(self) -> Optional[Vertex]:
        for v in self.vertices.values():
            if v.type == VertexType.FINISH:
                return v
        return None

    def euclidean_distance(self, u_id: int, v_id: int) -> float:
        u = self.vertices[u_id]
        v = self.vertices[v_id]
        return math.hypot(u.x - v.x, u.y - v.y)

    def copy(self) -> "TrackGraph":
        """Creates a deep copy of the graph topology and state."""
        new_g = TrackGraph(self.name)
        for v in self.vertices.values():
            new_g.add_vertex(Vertex(
                id=v.id, x=v.x, y=v.y, type=v.type,
                checkpointOrder=v.checkpointOrder, active=v.active
            ))
        for e in self.edges.values():
            new_edge = Edge(
                id=e.id, from_node=e.from_node, to_node=e.to_node,
                distance=e.distance, baseTime=e.baseTime, fuelCost=e.fuelCost,
                difficulty=e.difficulty, status=e.status, isShortcut=e.isShortcut,
                directed=e.directed, active_effects=dict(e.active_effects)
            )
            new_g.add_edge(new_edge)
        return new_g
