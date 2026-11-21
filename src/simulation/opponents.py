"""
Deterministic AI Opponent Controllers matching Section 4.4.
Opponent 1: Fixed main route, fixed detour on blockage, refuels below 25% at first eligible station.
Opponent 2: Shortcut seeker, falls back to main route, refuels below 25% at first eligible station.
Opponent 3: Minimum total distance optimizer, dynamic rerouting, refuels at nearest reachable station.
"""

from typing import List, Optional
from src.core.graph import TrackGraph
from src.core.models import Racer, EdgeStatus, VertexType
from src.algorithms.routing import dijkstra_search, astar_search, plan_checkpoint_route
from src.core.cost import COST_PRESETS, CostWeights


class OpponentController:
    @staticmethod
    def plan_next_route(racer: Racer, graph: TrackGraph) -> List[int]:
        """
        Determines the route vertices for the racer based on their deterministic strategy.
        """
        current_v = racer.currentVertex

        if racer.strategyType == "fixed_main":
            # Opponent 1: Preserves main perimeter sequence, routes sequentially through checkpoints
            # If road blocked, computes standard detour
            stats = plan_checkpoint_route(
                graph, current_v, racer.nextCheckpoint, 
                weights=COST_PRESETS["Balanced"], algorithm="Dijkstra"
            )
            return stats.path

        elif racer.strategyType == "shortcut_seeker":
            # Opponent 2: Prioritizes open shortcuts (Speed preset with heavy emphasis on shortcuts)
            stats = plan_checkpoint_route(
                graph, current_v, racer.nextCheckpoint, 
                weights=COST_PRESETS["Speed"], algorithm="A*"
            )
            return stats.path

        elif racer.strategyType == "shortest_distance":
            # Opponent 3: Distance-only minimization (weights: w_d=1.0, others=0.0)
            dist_weights = CostWeights(w_d=1.0, w_t=0.0, w_f=0.0, w_r=0.0, w_o=0.0, name="DistanceMin")
            stats = plan_checkpoint_route(
                graph, current_v, racer.nextCheckpoint, 
                weights=dist_weights, algorithm="Dijkstra"
            )
            return stats.path

        else:
            # Default / Human planned route fallback
            stats = plan_checkpoint_route(
                graph, current_v, racer.nextCheckpoint, 
                weights=COST_PRESETS["Balanced"], algorithm="A*"
            )
            return stats.path

    @staticmethod
    def should_refuel(racer: Racer, at_station_vertex: bool) -> bool:
        """
        All opponents refuel if fuel is below 25% (25 units) when visiting an active fuel station.
        """
        return at_station_vertex and racer.fuel < 25.0
