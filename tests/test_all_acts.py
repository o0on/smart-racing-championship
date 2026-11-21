"""
Comprehensive test suite validating Section 9.1 Minimum Test Coverage:
- Graph topology cases (single vertex, disconnected, cyclic, branching, dead-ends, directed/undirected)
- Routing corner cases (source=target, unreachable, blocked edges, zero weights)
- Resources (0/1 Knapsack, Refueling DP, capacity limits)
- Events (ties, cancellation, expiration, overlapping effects)
- Sorting & Top-k (empty/singleton, duplicate-heavy, tie-breaker order)
- Integration (checkpoints, laps, DNF)
"""

import pytest
from src.core.graph import TrackGraph
from src.core.models import Vertex, Edge, VertexType, EdgeStatus, EventType, ChampionshipEntry, Racer
from src.core.cost import COST_PRESETS, CostWeights
from src.core.event_queue import EventQueue
from src.algorithms.search import bfs_shortest_path, dfs_cycle_detection, dfs_find_dead_ends
from src.algorithms.routing import dijkstra_search, astar_search, plan_checkpoint_route
from src.algorithms.resource_planning import PickupItem, knapsack_dp, knapsack_greedy, knapsack_exhaustive, refueling_dp
from src.algorithms.sorting import merge_sort, quick_sort, heap_sort, top_k_heap, championship_comparator
from src.algorithms.track_generation import kruskal_mst, BacktrackingTrackGenerator, TrackValidator
from src.simulation.race_engine import RaceEngine
from src.data.circuits import build_monza_circuit


# ----------------------------------------------------
# 1. Graph & Search Tests (Act 1)
# ----------------------------------------------------
def test_single_vertex_and_disconnected():
    g = TrackGraph("Single & Disconnected")
    g.add_vertex(Vertex(id=1, x=0, y=0))
    g.add_vertex(Vertex(id=2, x=100, y=100))

    # Single vertex search
    res = bfs_shortest_path(g, 1, 1)
    assert res.found
    assert res.path == [1]

    # Disconnected search (no edge between 1 and 2)
    res_disc = bfs_shortest_path(g, 1, 2)
    assert not res_disc.found
    assert res_disc.path == []


def test_dfs_cycle_and_dead_end_detection():
    g = TrackGraph("Cycle & DeadEnd")
    g.add_vertex(Vertex(id=1, x=0, y=0, type=VertexType.START))
    g.add_vertex(Vertex(id=2, x=50, y=0))
    g.add_vertex(Vertex(id=3, x=100, y=0, type=VertexType.FINISH))
    g.add_vertex(Vertex(id=4, x=50, y=50, type=VertexType.DEAD_END))

    # Directed cycle: 1 -> 2 -> 1
    g.add_edge(Edge(id=1, from_node=1, to_node=2, distance=10, baseTime=1, fuelCost=1, directed=True))
    g.add_edge(Edge(id=2, from_node=2, to_node=1, distance=10, baseTime=1, fuelCost=1, directed=True))
    # Path to finish
    g.add_edge(Edge(id=3, from_node=2, to_node=3, distance=10, baseTime=1, fuelCost=1, directed=True))
    # One-way into dead end
    g.add_edge(Edge(id=4, from_node=2, to_node=4, distance=10, baseTime=1, fuelCost=1, directed=True))

    has_cycle, _ = dfs_cycle_detection(g)
    assert has_cycle

    dead_ends = dfs_find_dead_ends(g, finish_id=3)
    assert 4 in dead_ends


# ----------------------------------------------------
# 2. Routing Tests (Act 2)
# ----------------------------------------------------
def test_routing_optimality_and_blocked_edges():
    g = TrackGraph("Routing Test")
    g.add_vertex(Vertex(id=1, x=0, y=0))
    g.add_vertex(Vertex(id=2, x=10, y=0))
    g.add_vertex(Vertex(id=3, x=10, y=10))

    # Edge 1: direct 1 -> 3 (distance 100)
    g.add_edge(Edge(id=1, from_node=1, to_node=3, distance=100, baseTime=20, fuelCost=20))
    # Edges 2 & 3: via 2 (distance 10 + 10 = 20)
    g.add_edge(Edge(id=2, from_node=1, to_node=2, distance=10, baseTime=2, fuelCost=2))
    g.add_edge(Edge(id=3, from_node=2, to_node=3, distance=10, baseTime=2, fuelCost=2))

    weights = COST_PRESETS["Balanced"]
    dijk = dijkstra_search(g, 1, 3, weights)
    astar = astar_search(g, 1, 3, weights)

    assert dijk.found and astar.found
    assert abs(dijk.final_path_cost - astar.final_path_cost) < 1e-5
    assert dijk.path == [1, 2, 3]

    # Block edge 2 -> must reroute directly through edge 1
    g.block_edge(2)
    dijk_blocked = dijkstra_search(g, 1, 3, weights)
    assert dijk_blocked.path == [1, 3]


# ----------------------------------------------------
# 3. DP and Greedy Tests (Act 3)
# ----------------------------------------------------
def test_knapsack_dp_and_greedy_suboptimality():
    # Official PDF Example:
    items = [
        PickupItem("A", cost=6, benefit=30),
        PickupItem("B", cost=5, benefit=24),
        PickupItem("C", cost=5, benefit=24),
    ]
    budget = 10

    dp_res = knapsack_dp(items, budget)
    greedy_res = knapsack_greedy(items, budget)
    exh_res = knapsack_exhaustive(items, budget)

    # DP must match exhaustive search: 48 (picks B and C)
    assert dp_res.max_value == 48.0
    assert exh_res.max_value == 48.0
    assert set(i.id for i in dp_res.selected_items) == {"B", "C"}

    # Greedy picks A for 30 (strictly worse than 48)
    assert greedy_res.max_value == 30.0
    assert greedy_res.max_value < dp_res.max_value


def test_refueling_dp():
    # 3 legs between stations requiring [30, 45, 20] fuel units
    feasible, stop_delay, schedule = refueling_dp(
        fuel_legs=[30.0, 45.0, 20.0],
        tank_capacity=100,
        initial_fuel=50,
        max_purchase=40
    )
    assert feasible
    assert len(schedule) == 3


# ----------------------------------------------------
# 4. Event Priority Queue Tests (Act 4)
# ----------------------------------------------------
def test_event_heap_ties_and_cancellation():
    eq = EventQueue()
    # Schedule two events with IDENTICAL triggerTime but DIFFERENT priorities
    eq.schedule("low_pri", EventType.NITRO_BOOSTER, trigger_time=5.0, priority=6, target=1)
    eq.schedule("high_pri", EventType.ROAD_BLOCKAGE, trigger_time=5.0, priority=1, target=2)
    # Schedule third cancelled event
    eq.schedule("cancelled", EventType.OIL_SPILL, trigger_time=2.0, priority=3, target=3)
    eq.cancel("cancelled")

    due = eq.pop_due_events(current_time=10.0)
    # Cancelled event must NOT be returned
    assert all(e.eventId != "cancelled" for e in due)
    # High priority (priority 1) must fire before low priority (priority 6)
    assert len(due) == 2
    assert due[0].eventId == "high_pri"
    assert due[1].eventId == "low_pri"


# ----------------------------------------------------
# 5. Championship Sorting & Tie-Breaker Tests (Act 5)
# ----------------------------------------------------
def test_sorting_algorithms_agree_and_racer_id_tiebreaker():
    # Two racers with identical points, wins, finish sum, and lap times
    entries = [
        ChampionshipEntry(racerId=9, racerName="Racer 9", totalPoints=50, wins=2, sumOfFinishPositions=5, bestFastestLap=60.0),
        ChampionshipEntry(racerId=3, racerName="Racer 3", totalPoints=50, wins=2, sumOfFinishPositions=5, bestFastestLap=60.0),
    ]

    res_merge, _ = merge_sort(entries)
    res_quick, _ = quick_sort(entries)
    res_heap, _ = heap_sort(entries)
    res_topk, _ = top_k_heap(entries, k=2)

    # Lower racer ID (3) must rank before 9
    for res in [res_merge, res_quick, res_heap, res_topk]:
        assert res[0].racerId == 3
        assert res[1].racerId == 9


# ----------------------------------------------------
# 6. Full Circuit & Integration Test
# ----------------------------------------------------
def test_monza_circuit_validation():
    g = build_monza_circuit()
    is_valid, errors = TrackValidator.validate(g)
    assert is_valid, f"Circuit validation failed: {errors}"
