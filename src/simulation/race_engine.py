"""
Real-time / Step-wise Race Engine matching Sections 4.2 - 4.6.
Manages multi-lap checkpoint progression, fuel/nitro dynamics, deterministic AI updates,
event queue integration, and DNF / finish detection.
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
import math
from src.core.graph import TrackGraph
from src.core.models import Racer, RaceResult, VertexType, EdgeStatus
from src.core.event_queue import EventQueue
from src.simulation.opponents import OpponentController


POINTS_TABLE = [25, 18, 15, 12, 10, 8, 6, 4, 2, 1]


@dataclass
class RacerSimState:
    racer: Racer
    planned_path: List[int] = field(default_factory=list)
    path_index: int = 0
    progress_on_edge: float = 0.0  # 0.0 (at from_node) to 1.0 (at to_node)
    current_edge_id: Optional[int] = None
    refuel_pause_remaining: float = 0.0
    lap_start_time: float = 0.0
    best_lap_time: float = float('inf')


class RaceEngine:
    def __init__(self, 
                 graph: TrackGraph, 
                 racers: List[Racer], 
                 total_laps: int = 2, 
                 event_queue: Optional[EventQueue] = None):
        self.graph = graph
        self.total_laps = total_laps
        self.event_queue = event_queue if event_queue is not None else EventQueue()
        self.sim_time: float = 0.0
        self.is_race_over: bool = False
        self.finish_order: List[Racer] = []

        self.num_checkpoints = len(graph.get_checkpoints_in_order())
        start_v = graph.get_start_vertex()
        start_id = start_v.id if start_v else 1

        self.states: Dict[int, RacerSimState] = {}
        for r in racers:
            r.currentVertex = start_id
            r.fuel = 100.0
            r.nitroCharges = 1  # 1 initial nitro charge
            r.lap = 0
            r.nextCheckpoint = 1
            r.isFinished = False
            r.isDNF = False
            state = RacerSimState(racer=r)
            state.planned_path = OpponentController.plan_next_route(r, graph)
            state.path_index = 0
            self.states[r.id] = state

    def get_occupied_edge_ids(self) -> set[int]:
        """Returns IDs of edges currently being traversed by active (non-finished, non-DNF) racers."""
        return {
            s.current_edge_id
            for s in self.states.values()
            if not s.racer.isFinished and not s.racer.isDNF and s.current_edge_id is not None and s.progress_on_edge > 0.0
        }

    def update(self, dt: float) -> None:
        """
        Advances the simulation by dt seconds.
        Processes event queue, moves racers along edges, consumes fuel/nitro,
        and checks race finish conditions.
        """
        if self.is_race_over:
            return

        self.sim_time += dt

        # 1. Process due events from Min-Heap
        route_changed = self.event_queue.process_due_events(
            self.sim_time,
            self.graph,
            occupied_edge_ids=self.get_occupied_edge_ids(),
        )
        if route_changed:
            # Recompute routes for racers whose upcoming planned edges are blocked
            for s in self.states.values():
                if not s.racer.isFinished and not s.racer.isDNF:
                    self._validate_and_replan_if_blocked(s)

        # 2. Update each racer
        active_racers = 0
        for s in self.states.values():
            r = s.racer
            if r.isFinished or r.isDNF:
                continue

            active_racers += 1
            self._update_racer_movement(s, dt)

        if active_racers == 0:
            self.is_race_over = True

    def _validate_and_replan_if_blocked(self, s: RacerSimState) -> None:
        """Recomputes planned route if upcoming edge is blocked."""
        r = s.racer
        if s.path_index + 1 < len(s.planned_path):
            u = s.planned_path[s.path_index]
            v = s.planned_path[s.path_index + 1]
            # Check edge between u and v
            blocked = False
            for edge in self.graph.adj.get(u, []):
                if (edge.to_node == v or (not edge.directed and edge.from_node == v)):
                    if edge.status == EdgeStatus.BLOCKED:
                        blocked = True
                        break
            if blocked:
                new_path = OpponentController.plan_next_route(r, self.graph)
                if new_path:
                    s.planned_path = new_path
                    s.path_index = 0
                else:
                    # No viable route available
                    r.isDNF = True
                    r.dnfReason = "No legal route to checkpoint"

    def _update_racer_movement(self, s: RacerSimState, dt: float) -> None:
        r = s.racer
        r.totalTime = self.sim_time

        # Handle refuel pause
        if s.refuel_pause_remaining > 0:
            s.refuel_pause_remaining = max(0.0, s.refuel_pause_remaining - dt)
            return

        # Ensure valid path exists
        if s.path_index >= len(s.planned_path) - 1:
            # Reached end of current plan, recompute next leg
            new_path = OpponentController.plan_next_route(r, self.graph)
            if new_path and len(new_path) > 1:
                s.planned_path = new_path
                s.path_index = 0
            else:
                return

        u_id = s.planned_path[s.path_index]
        v_id = s.planned_path[s.path_index + 1]
        u = self.graph.vertices[u_id]
        v = self.graph.vertices[v_id]

        # Find edge
        edge = None
        for e in self.graph.adj.get(u_id, []):
            if e.to_node == v_id or (not e.directed and e.from_node == v_id):
                edge = e
                break

        if not edge or edge.status == EdgeStatus.BLOCKED:
            self._validate_and_replan_if_blocked(s)
            return

        s.current_edge_id = edge.id

        # Calculate edge traversal speed directly from edge.distance / edge.baseTime
        # (Section 3.1: baseTime is estimated travel time at normal speed)
        nominal_speed = edge.distance / max(0.1, edge.baseTime)
        extra_diff = max(0, edge.effective_difficulty - edge.difficulty)
        oil_penalty = max(0.4, 1.0 - 0.12 * extra_diff)
        speed_cap = edge.speed_cap_multiplier
        sim_speed_scale = 1.4

        nitro_mult = 1.0
        fuel_mult = 1.0
        if r.activeNitroRemaining > 0:
            r.activeNitroRemaining = max(0.0, r.activeNitroRemaining - dt)
            nitro_mult = 1.5
            fuel_mult = 2.0
        elif not r.isHuman and r.nitroCharges > 0 and edge.isShortcut:
            # AI activates nitro on shortcuts
            r.nitroCharges -= 1
            r.activeNitroRemaining = 4.0
            nitro_mult = 1.5
            fuel_mult = 2.0

        effective_speed = nominal_speed * oil_penalty * speed_cap * nitro_mult * sim_speed_scale
        edge_length = max(1.0, edge.distance)

        # Advance along edge
        dist_moved = effective_speed * dt
        fraction_moved = dist_moved / edge_length
        s.progress_on_edge += fraction_moved

        # Consume fuel
        fuel_per_unit_dist = (edge.fuelCost / edge_length) * (1.0 + 0.1 * (edge.effective_difficulty - 1))
        fuel_spent = dist_moved * fuel_per_unit_dist * fuel_mult
        r.fuel -= fuel_spent

        if r.fuel <= 0.0:
            r.fuel = 0.0
            r.isDNF = True
            r.dnfReason = "Ran out of fuel"
            return

        # Check if arrived at vertex v
        if s.progress_on_edge >= 1.0:
            s.progress_on_edge = 0.0
            s.current_edge_id = None
            s.path_index += 1
            r.currentVertex = v_id
            r.pathHistory.append(v_id)

            self._on_reach_vertex(s, v)

    def _on_reach_vertex(self, s: RacerSimState, v) -> None:
        r = s.racer

        # Checkpoint check
        if v.type == VertexType.CHECKPOINT and v.checkpointOrder == r.nextCheckpoint:
            r.nextCheckpoint += 1

        # Service: Fuel Station
        if v.type == VertexType.FUEL_STATION and v.active:
            if OpponentController.should_refuel(r, at_station_vertex=True):
                # Refuel up to 40 units, cap 100
                purchased = min(40.0, 100.0 - r.fuel)
                if purchased > 0:
                    r.fuel += purchased
                    s.refuel_pause_remaining = 3.0  # 3-second pit stop

        # Service: Nitro Pickup
        if v.type == VertexType.NITRO_PICKUP and v.active:
            if r.nitroCharges < 3:
                r.nitroCharges += 1
                v.active = False  # Collected

        # Finish vertex / Lap completion check
        finish_v = self.graph.get_finish_vertex()
        if finish_v and v.id == finish_v.id:
            # Check if all checkpoints completed in order
            if r.nextCheckpoint > self.num_checkpoints:
                lap_time = self.sim_time - s.lap_start_time
                if lap_time < s.best_lap_time:
                    s.best_lap_time = lap_time
                s.lap_start_time = self.sim_time

                r.lap += 1
                r.nextCheckpoint = 1  # Reset for next lap

                if r.lap >= self.total_laps:
                    r.isFinished = True
                    self.finish_order.append(r)

        # If fuel dropped below 35% and no active fuel station is ahead on the planned path, detour now
        if not r.isFinished and not r.isDNF and r.fuel < 35.0:
            upcoming = s.planned_path[s.path_index:]
            has_station_ahead = any(
                self.graph.vertices[vid].type == VertexType.FUEL_STATION and self.graph.vertices[vid].active
                for vid in upcoming
            )
            if not has_station_ahead:
                detour = OpponentController.plan_next_route(r, self.graph)
                if detour and len(detour) > 1:
                    s.planned_path = detour
                    s.path_index = 0

    def replan_racer(self, racer_id: int, force_refuel: bool = False) -> None:
        """Recomputes upcoming route from the racer's next vertex when strategy/preset changes."""
        if racer_id not in self.states:
            return
        s = self.states[racer_id]
        r = s.racer
        if r.isFinished or r.isDNF:
            return
        if s.progress_on_edge > 0 and s.path_index + 1 < len(s.planned_path):
            # Keep current in-progress edge, replan from next arrival vertex
            u_cur = s.planned_path[s.path_index]
            v_next = s.planned_path[s.path_index + 1]
            saved_v = r.currentVertex
            r.currentVertex = v_next
            tail = OpponentController.plan_next_route(r, self.graph, force_refuel=force_refuel)
            r.currentVertex = saved_v
            if tail:
                s.planned_path = [u_cur] + tail
                s.path_index = 0
        else:
            new_path = OpponentController.plan_next_route(r, self.graph, force_refuel=force_refuel)
            if new_path:
                s.planned_path = new_path
                s.path_index = 0

    def trigger_nitro(self, racer_id: int) -> bool:
        """Manually triggers nitro for a racer (e.g. human player)."""
        if racer_id in self.states:
            r = self.states[racer_id].racer
            if r.nitroCharges > 0 and r.activeNitroRemaining <= 0:
                r.nitroCharges -= 1
                r.activeNitroRemaining = 4.0
                return True
        return False

    def get_racer_position(self, racer_id: int) -> Tuple[float, float]:
        """Calculates interpolated (x, y) coordinates for rendering."""
        if racer_id not in self.states:
            return 0.0, 0.0
        s = self.states[racer_id]
        if s.path_index >= len(s.planned_path) - 1:
            v = self.graph.vertices[s.racer.currentVertex]
            return v.x, v.y

        u = self.graph.vertices[s.planned_path[s.path_index]]
        v = self.graph.vertices[s.planned_path[s.path_index + 1]]
        t = s.progress_on_edge
        x = u.x + (v.x - u.x) * t
        y = u.y + (v.y - u.y) * t
        return x, y

    def compute_race_results(self, race_id: int) -> List[RaceResult]:
        """Generates RaceResult records with official championship points."""
        results: List[RaceResult] = []
        pos = 1

        # Finished racers ordered by finish arrival time
        for r in self.finish_order:
            pts = POINTS_TABLE[pos - 1] if pos <= len(POINTS_TABLE) else 0
            best_lap = self.states[r.id].best_lap_time
            results.append(RaceResult(
                raceId=race_id,
                racerId=r.id,
                finishPosition=pos,
                finishTime=r.totalTime,
                fastestLap=best_lap if best_lap != float('inf') else r.totalTime,
                pointsAwarded=pts,
                isDNF=False
            ))
            pos += 1

        # Unfinished / DNF racers
        for s in self.states.values():
            r = s.racer
            if not r.isFinished:
                results.append(RaceResult(
                    raceId=race_id,
                    racerId=r.id,
                    finishPosition=pos,
                    finishTime=float('inf'),
                    fastestLap=s.best_lap_time if s.best_lap_time != float('inf') else 999.0,
                    pointsAwarded=0,
                    isDNF=True
                ))
                pos += 1

        return results
