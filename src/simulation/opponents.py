"""
Deterministic AI Opponent Controllers and Human Strategy Routing matching Section 4.4.
Opponent 1: Fixed main route (avoids shortcuts unless main route blocked), refuels below 30% at first eligible station.
Opponent 2: Shortcut seeker (Speed preset), falls back to main route if closed, refuels below 30%.
Opponent 3: Minimum total distance optimizer, dynamic rerouting, refuels at nearest reachable station.
Human: Uses player-selected Cost Preset (Balanced, Speed, Economy, Safety).
"""

from typing import List, Optional
from src.core.graph import TrackGraph
from src.core.models import Racer, EdgeStatus, VertexType
from src.algorithms.routing import dijkstra_search, astar_search, plan_checkpoint_route
from src.core.cost import COST_PRESETS, CostWeights


class OpponentController:
    @staticmethod
    def _get_weights_and_algo(racer: Racer):
        if racer.isHuman:
            preset_name = racer.strategyType if racer.strategyType in COST_PRESETS else "Balanced"
            return COST_PRESETS[preset_name], "A*"
        if racer.strategyType == "fixed_main":
            return COST_PRESETS["Safety"], "Dijkstra"
        if racer.strategyType == "shortcut_seeker":
            return COST_PRESETS["Speed"], "A*"
        if racer.strategyType == "shortest_distance":
            return CostWeights(w_d=1.0, w_t=0.0, w_f=0.0, w_r=0.0, w_o=0.0, name="DistanceMin"), "Dijkstra"
        return COST_PRESETS["Balanced"], "A*"

    @staticmethod
    def _plan_without_shortcuts(graph: TrackGraph, racer: Racer, weights: CostWeights) -> List[int]:
        """Plans checkpoint route avoiding designated shortcuts unless no main route exists."""
        # Temporarily exclude open shortcuts by checking a lightweight copy of statuses
        saved = {}
        for eid, edge in graph.edges.items():
            if edge.isShortcut and edge.status == EdgeStatus.OPEN:
                saved[eid] = edge.status
                edge.status = EdgeStatus.BLOCKED
        try:
            res = plan_checkpoint_route(graph, racer.currentVertex, racer.nextCheckpoint, weights, algorithm="Dijkstra")
        finally:
            for eid, st in saved.items():
                graph.edges[eid].status = st

        if res.found:
            return res.path
        # Fall back to all available edges if main route is blocked
        fallback = plan_checkpoint_route(graph, racer.currentVertex, racer.nextCheckpoint, weights, algorithm="Dijkstra")
        return fallback.path

    @staticmethod
    def _plan_with_fuel_detour(graph: TrackGraph,
                               racer: Racer,
                               weights: CostWeights,
                               algorithm: str) -> Optional[List[int]]:
        """Finds nearest reachable active fuel station and routes current -> station -> remaining checkpoints."""
        stations = [v for v in graph.vertices.values() if v.type == VertexType.FUEL_STATION and v.active]
        if not stations:
            return None

        search_fn = astar_search if algorithm == "A*" else dijkstra_search
        best_leg = None
        for st in stations:
            if st.id == racer.currentVertex:
                continue
            leg = search_fn(graph, racer.currentVertex, st.id, weights)
            if leg.found:
                if best_leg is None or leg.final_path_cost < best_leg.final_path_cost:
                    best_leg = leg

        if best_leg is None:
            return None

        station_id = best_leg.path[-1]
        after_station = plan_checkpoint_route(graph, station_id, racer.nextCheckpoint, weights, algorithm=algorithm)
        if not after_station.found:
            return None

        return best_leg.path + after_station.path[1:]

    @staticmethod
    def plan_next_route(racer: Racer, graph: TrackGraph, force_refuel: bool = False) -> List[int]:
        """
        Determines the route vertices for the racer based on their deterministic strategy,
        current fuel state, and checkpoint progression.
        """
        weights, algo = OpponentController._get_weights_and_algo(racer)

        # Detour to nearest active fuel station if fuel is low (< 35%) or requested
        if force_refuel or racer.fuel < 35.0:
            detour = OpponentController._plan_with_fuel_detour(graph, racer, weights, algo)
            if detour and len(detour) > 1:
                return detour

        if not racer.isHuman and racer.strategyType == "fixed_main":
            return OpponentController._plan_without_shortcuts(graph, racer, weights)

        stats = plan_checkpoint_route(
            graph, racer.currentVertex, racer.nextCheckpoint,
            weights=weights, algorithm=algo
        )
        return stats.path

    @staticmethod
    def should_refuel(racer: Racer, at_station_vertex: bool, force_refuel: bool = False) -> bool:
        """
        Refuels at an active fuel station if fuel is below 45% (or manually requested),
        so cars arriving via a <30% detour always fill up.
        """
        return at_station_vertex and (force_refuel or racer.fuel < 45.0)
