"""
Experiment 2: Empirical Study of Dijkstra vs A*
Benchmarks runtime, expanded vertices, relaxed edges, heap operations, and verifies
equal optimal path cost under admissible Euclidean heuristics.
"""

import time
import random
import pandas as pd
from src.core.graph import TrackGraph
from src.core.models import Vertex, Edge
from src.core.cost import COST_PRESETS
from src.algorithms.routing import dijkstra_search, astar_search
from src.data.circuits import build_monza_circuit, build_alpine_circuit, build_cyber_circuit


def run_experiment_2() -> pd.DataFrame:
    print("Running Experiment 2: Dijkstra vs A*...")
    circuits = [
        ("Monza Grand Prix", build_monza_circuit(), 1, 15),
        ("Alpine Valley", build_alpine_circuit(), 1, 15),
        ("Cyber City Grid", build_cyber_circuit(), 1, 15),
    ]

    records = []
    weights = COST_PRESETS["Balanced"]

    for name, g, start, goal in circuits:
        # Run Dijkstra 5 times
        dijk_times = []
        dijk_res = None
        for _ in range(5):
            t0 = time.perf_counter()
            dijk_res = dijkstra_search(g, start, goal, weights)
            dijk_times.append((time.perf_counter() - t0) * 1000.0)

        # Run A* 5 times
        astar_times = []
        astar_res = None
        for _ in range(5):
            t0 = time.perf_counter()
            astar_res = astar_search(g, start, goal, weights)
            astar_times.append((time.perf_counter() - t0) * 1000.0)

        # Verify equal optimal cost
        cost_diff = abs(dijk_res.final_path_cost - astar_res.final_path_cost)
        is_equal_cost = cost_diff < 1e-5

        records.append({
            "Circuit": name,
            "Nodes": len(g.vertices),
            "Edges": len(g.edges),
            "Dijk_Time_ms": sum(dijk_times) / len(dijk_times),
            "Dijk_Expanded": dijk_res.expanded_vertices,
            "Dijk_HeapOps": dijk_res.heap_operations,
            "AStar_Time_ms": sum(astar_times) / len(astar_times),
            "AStar_Expanded": astar_res.expanded_vertices,
            "AStar_HeapOps": astar_res.heap_operations,
            "Costs_Match": is_equal_cost,
            "Optimal_Cost": dijk_res.final_path_cost
        })

    df = pd.DataFrame(records)
    print(df.to_string(index=False))
    return df


if __name__ == "__main__":
    run_experiment_2()
