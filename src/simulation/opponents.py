"""
Deterministic AI Opponent Controllers and Human Strategy Routing matching Section 4.4.
Opponent 1: Fixed main route (avoids shortcuts unless main route blocked), refuels below 30% at first eligible station.
Opponent 2: Shortcut seeker (Speed preset), falls back to main route if closed, refuels below 30%.
Opponent 3: Minimum total distance optimizer, dynamic rerouting, refuels at nearest reachable station.
Human: Uses player-selected Cost Preset (Balanced, Speed, Economy, Safety).
"""

from typing import List, Optional, Set
from src.core.graph import TrackGraph
from src.core.models import Racer, EdgeStatus, VertexType
from src.algorithms.routing import dijkstra_search, astar_search, plan_checkpoint_route
from src.algorithms.resource_planning import PickupItem, knapsack_dp, refueling_dp
from src.core.cost import COST_PRESETS, CostWeights, calculate_fuel_consumption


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
    def _estimate_path_fuel(graph: TrackGraph, path: List[int]) -> float:
        total = 0.0
        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]
            best_f = None
            for nbr, edge in graph.get_outgoing_edges(u, include_blocked=False):
                if nbr == v:
                    fc = calculate_fuel_consumption(edge)
                    if best_f is None or fc < best_f:
                        best_f = fc
            if best_f is not None:
                total += best_f
        return total

    @staticmethod
    def recommend_nitro_pickups(racer: Racer, graph: TrackGraph, budget: int) -> Set[int]:
        """Uses Act 3 0/1 Knapsack DP to select worthwhile active nitro bypass vertices within fuel budget."""
        if budget <= 0 or racer.nitroCharges >= 3:
            return set()
        items: List[PickupItem] = []
        for v in sorted(graph.vertices.values(), key=lambda x: x.id):
            if v.type != VertexType.NITRO_PICKUP or not v.active:
                continue
            outgoing = graph.get_outgoing_edges(v.id, include_blocked=False)
            if not outgoing:
                continue
            fuel_cost = sum(calculate_fuel_consumption(e) for _, e in outgoing)
            cost_int = max(1, int(round(fuel_cost)))
            benefit = 25.0 + (3 - racer.nitroCharges) * 10.0
            items.append(PickupItem(id=str(v.id), cost=cost_int, benefit=benefit, name=f"Nitro@{v.id}"))
        if not items:
            return set()
        dp_res = knapsack_dp(items, budget=budget, store_table=False)
        return {int(it.id) for it in dp_res.selected_items}

    @staticmethod
    def _splice_nitro_pickups(graph: TrackGraph, path: List[int], pickup_ids: Set[int]) -> List[int]:
        """Splices active nitro pickup bypasses (u -> pickup -> v) into path when directly adjacent."""
        if not pickup_ids or len(path) < 2:
            return path
        out = [path[0]]
        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]
            spliced = None
            for pid in sorted(pickup_ids):
                u_nbrs = {nbr for nbr, _ in graph.get_outgoing_edges(u, include_blocked=False)}
                p_nbrs = {nbr for nbr, _ in graph.get_outgoing_edges(pid, include_blocked=False)}
                if pid in u_nbrs and v in p_nbrs and pid not in out:
                    spliced = pid
                    break
            if spliced is not None:
                out.append(spliced)
                pickup_ids = pickup_ids - {spliced}
            out.append(v)
        return out

    @staticmethod
    def plan_next_route(racer: Racer, graph: TrackGraph, force_refuel: bool = False) -> List[int]:
        """
        Determines the route vertices for the racer based on their deterministic strategy,
        current fuel state, Act 3 DP refueling/knapsack checks, and checkpoint progression.
        """
        weights, algo = OpponentController._get_weights_and_algo(racer)

        if not racer.isHuman and racer.strategyType == "fixed_main":
            base_path = OpponentController._plan_without_shortcuts(graph, racer, weights)
        else:
            stats = plan_checkpoint_route(
                graph, racer.currentVertex, racer.nextCheckpoint,
                weights=weights, algorithm=algo
            )
            base_path = stats.path

        # Check Act 3 Refueling DP feasibility on planned remaining legs
        est_fuel = OpponentController._estimate_path_fuel(graph, base_path)
        feasible_no_stop, _, _ = refueling_dp(
            fuel_legs=[est_fuel],
            tank_capacity=100,
            initial_fuel=max(0, int(racer.fuel)),
            max_purchase=0,
        )

        # Detour to nearest active fuel station if fuel is low (< 35%), infeasible, or requested
        if force_refuel or racer.fuel < 35.0 or (not feasible_no_stop and racer.fuel < 50.0):
            detour = OpponentController._plan_with_fuel_detour(graph, racer, weights, algo)
            if detour and len(detour) > 1:
                return detour

        # For racers open to detours with spare fuel, use Knapsack DP for active nitro pickups
        if (racer.isHuman or racer.strategyType in ("shortcut_seeker", "Balanced", "Speed")) and racer.fuel >= 45.0:
            spare_budget = max(0, int(racer.fuel - est_fuel - 20.0))
            picks = OpponentController.recommend_nitro_pickups(racer, graph, budget=spare_budget)
            if picks:
                base_path = OpponentController._splice_nitro_pickups(graph, base_path, picks)

        return base_path

    @staticmethod
    def should_refuel(racer: Racer, at_station_vertex: bool, force_refuel: bool = False) -> bool:
        """
        Refuels at an active fuel station if fuel is below 45% (or manually requested),
        so cars arriving via a <30% detour always fill up.
        """
        return at_station_vertex and (force_refuel or racer.fuel < 45.0)
