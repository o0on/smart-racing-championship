"""
Experiment 1: Empirical Study of BFS vs DFS
Benchmarks runtime, visited vertices, and examined edges across varying graph sizes
(sparse and dense) to evaluate observed growth against O(V+E).
"""

import time
import random
import pandas as pd
from src.core.graph import TrackGraph
from src.core.models import Vertex, Edge, VertexType, EdgeStatus
from src.algorithms.search import bfs_shortest_path, dfs_cycle_detection


def generate_benchmark_graph(num_vertices: int, edge_density: float = 0.1) -> TrackGraph:
    g = TrackGraph(name=f"Bench_{num_vertices}")
    for i in range(num_vertices):
        g.add_vertex(Vertex(id=i, x=float(i * 10), y=float(i * 10)))

    edge_id = 0
    # Connect in a ring first to guarantee connectivity
    for i in range(num_vertices):
        j = (i + 1) % num_vertices
        g.add_edge(Edge(id=edge_id, from_node=i, to_node=j, distance=10.0, baseTime=1.0, fuelCost=1.0))
        edge_id += 1

    # Add random extra edges based on edge_density
    max_extra = int(num_vertices * (num_vertices - 1) * 0.5 * edge_density)
    added = 0
    while added < max_extra:
        u = random.randint(0, num_vertices - 1)
        v = random.randint(0, num_vertices - 1)
        if u != v:
            g.add_edge(Edge(id=edge_id, from_node=u, to_node=v, distance=15.0, baseTime=1.5, fuelCost=1.5))
            edge_id += 1
            added += 1

    return g


def run_experiment_1() -> pd.DataFrame:
    print("Running Experiment 1: BFS vs DFS...")
    records = []
    sizes = [20, 50, 100, 200, 500]
    densities = [0.05, 0.20]  # Sparse vs Denser

    for n in sizes:
        for dens in densities:
            graph = generate_benchmark_graph(n, dens)
            total_edges = len(graph.edges)

            # Repeat 5 runs for timing
            bfs_times = []
            bfs_visited = 0
            bfs_edges = 0
            for _ in range(5):
                t0 = time.perf_counter()
                res = bfs_shortest_path(graph, start_id=0, goal_id=n - 1)
                bfs_times.append((time.perf_counter() - t0) * 1000.0)
                bfs_visited = res.visited_vertices
                bfs_edges = res.examined_edges

            dfs_times = []
            for _ in range(5):
                t0 = time.perf_counter()
                has_cycle, cycles = dfs_cycle_detection(graph)
                dfs_times.append((time.perf_counter() - t0) * 1000.0)

            records.append({
                "Vertices": n,
                "Edges": total_edges,
                "Type": "Sparse" if dens < 0.1 else "Dense",
                "BFS_Mean_Time_ms": sum(bfs_times) / len(bfs_times),
                "BFS_Visited": bfs_visited,
                "BFS_Examined_Edges": bfs_edges,
                "DFS_Cycle_Mean_Time_ms": sum(dfs_times) / len(dfs_times),
            })

    df = pd.DataFrame(records)
    print(df.to_string(index=False))
    return df


if __name__ == "__main__":
    run_experiment_1()
