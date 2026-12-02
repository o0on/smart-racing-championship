"""
Race Event Priority Queue implementation matching Section 4.5.
Uses custom BinaryMinHeap keyed by (triggerTime, priority, insertionSequence).
Supports lazy deletion and deterministic handling of simultaneous and expiring events.
"""

from typing import List, Optional, Dict
from src.core.models import Event, EventType
from src.core.min_heap import BinaryMinHeap
from src.core.graph import TrackGraph
from src.core.models import EdgeStatus, VertexType


class EventQueue:
    def __init__(self):
        self._heap = BinaryMinHeap[Event](key=lambda ev: (ev.triggerTime, ev.priority, ev.insertionSequence))
        self._seq_counter: int = 0
        self._events_by_id: Dict[str, Event] = {}

    def schedule(self, 
                 event_id: str, 
                 event_type: EventType, 
                 trigger_time: float, 
                 priority: int, 
                 target: int, 
                 duration: float = 0.0,
                 payload: Optional[dict] = None) -> Event:
        """Schedules a new race event with deterministic insertion sequence."""
        self._seq_counter += 1
        ev = Event(
            eventId=event_id,
            type=event_type,
            triggerTime=trigger_time,
            priority=priority,
            insertionSequence=self._seq_counter,
            targetEdgeOrVertex=target,
            duration=duration,
            cancelled=False,
            payload=payload or {}
        )
        self._events_by_id[event_id] = ev
        self._heap.insert(ev)
        return ev

    def cancel(self, event_id: str) -> bool:
        """Lazy deletion: mark event cancelled."""
        if event_id in self._events_by_id:
            self._events_by_id[event_id].cancelled = True
            return True
        return False

    def peek_next_trigger_time(self) -> Optional[float]:
        """Peeks top event, discarding cancelled events lazily."""
        while not self._heap.is_empty():
            top = self._heap.peek()
            if top.cancelled:
                self._heap.extract_min()
            else:
                return top.triggerTime
        return None

    def pop_due_events(self, current_time: float) -> List[Event]:
        """
        Extracts all valid events whose triggerTime <= current_time,
        strictly respecting the total heap order (triggerTime, priority, insertionSequence).
        """
        due: List[Event] = []
        while not self._heap.is_empty():
            top = self._heap.peek()
            if top.cancelled:
                self._heap.extract_min()
                continue
            if top.triggerTime <= current_time:
                ev = self._heap.extract_min()
                if not ev.cancelled:
                    due.append(ev)
            else:
                break
        return due

    def apply_event(self, ev: Event, graph: TrackGraph, occupied_edge_ids: set[int] | None = None) -> bool:
        """
        Applies a single event's state modification to the track graph.
        Schedules deterministic expiry events for temporary effects if duration > 0.
        Returns True if a graph topology or routing-critical cost changed (requiring route recalculation).
        If `occupied_edge_ids` is provided, refuses to block an edge currently occupied by a racer.
        """
        route_changed = False
        target_id = ev.targetEdgeOrVertex

        if ev.type == EventType.ROAD_BLOCKAGE:
            if occupied_edge_ids and target_id in occupied_edge_ids:
                return False
            edge = graph.get_edge(target_id)
            if edge and edge.status != EdgeStatus.BLOCKED:
                edge.status = EdgeStatus.BLOCKED
                route_changed = True
                if ev.duration > 0:
                    # Schedule clear event
                    self.schedule(
                        event_id=f"clear_{ev.eventId}",
                        event_type=EventType.ROAD_CLEAR,
                        trigger_time=ev.triggerTime + ev.duration,
                        priority=1,
                        target=target_id
                    )

        elif ev.type == EventType.ROAD_CLEAR:
            edge = graph.get_edge(target_id)
            if edge and edge.status == EdgeStatus.BLOCKED:
                edge.status = EdgeStatus.OPEN
                route_changed = True

        elif ev.type == EventType.SHORTCUT_TOGGLE:
            edge = graph.get_edge(target_id)
            if edge:
                if edge.status == EdgeStatus.OPEN and occupied_edge_ids and target_id in occupied_edge_ids:
                    return False
                edge.status = EdgeStatus.BLOCKED if edge.status == EdgeStatus.OPEN else EdgeStatus.OPEN
                route_changed = True

        elif ev.type == EventType.OIL_SPILL:
            edge = graph.get_edge(target_id)
            if edge:
                edge.active_effects[ev.eventId] = {
                    "difficulty_penalty": 2,
                    "hazard": True
                }
                route_changed = True
                if ev.duration > 0:
                    self.schedule(
                        event_id=f"clear_{ev.eventId}",
                        event_type=EventType.OIL_SPILL_CLEAR,
                        trigger_time=ev.triggerTime + ev.duration,
                        priority=3,
                        target=target_id,
                        payload={"effect_id": ev.eventId}
                    )

        elif ev.type == EventType.OIL_SPILL_CLEAR:
            edge = graph.get_edge(target_id)
            eff_id = ev.payload.get("effect_id", ev.eventId.replace("clear_", ""))
            if edge and eff_id in edge.active_effects:
                del edge.active_effects[eff_id]
                route_changed = True

        elif ev.type == EventType.SPEED_RESTRICTION:
            edge = graph.get_edge(target_id)
            if edge:
                cap_factor = ev.payload.get("cap_factor", 0.6)
                edge.active_effects[ev.eventId] = {
                    "speed_cap_factor": cap_factor
                }
                edge.status = EdgeStatus.RESTRICTED
                route_changed = True
                if ev.duration > 0:
                    self.schedule(
                        event_id=f"clear_{ev.eventId}",
                        event_type=EventType.SPEED_RESTRICTION_CLEAR,
                        trigger_time=ev.triggerTime + ev.duration,
                        priority=4,
                        target=target_id,
                        payload={"effect_id": ev.eventId}
                    )

        elif ev.type == EventType.SPEED_RESTRICTION_CLEAR:
            edge = graph.get_edge(target_id)
            eff_id = ev.payload.get("effect_id", ev.eventId.replace("clear_", ""))
            if edge and eff_id in edge.active_effects:
                del edge.active_effects[eff_id]
                if not any("speed_cap_factor" in eff for eff in edge.active_effects.values()):
                    if edge.status == EdgeStatus.RESTRICTED:
                        edge.status = EdgeStatus.OPEN
                route_changed = True

        elif ev.type == EventType.FUEL_STATION_TOGGLE:
            vertex = graph.get_vertex(target_id)
            if vertex and vertex.type == VertexType.FUEL_STATION:
                vertex.active = not vertex.active
                route_changed = True

        elif ev.type == EventType.NITRO_BOOSTER:
            vertex = graph.get_vertex(target_id)
            if vertex and vertex.type == VertexType.NITRO_PICKUP:
                vertex.active = True
                route_changed = True
                if ev.duration > 0:
                    self.schedule(
                        event_id=f"expire_{ev.eventId}",
                        event_type=EventType.NITRO_BOOSTER_EXPIRE,
                        trigger_time=ev.triggerTime + ev.duration,
                        priority=6,
                        target=target_id
                    )

        elif ev.type == EventType.NITRO_BOOSTER_EXPIRE:
            vertex = graph.get_vertex(target_id)
            if vertex and vertex.type == VertexType.NITRO_PICKUP:
                vertex.active = False
                route_changed = True

        return route_changed

    def process_due_events(self, current_time: float, graph: TrackGraph, occupied_edge_ids: set[int] | None = None) -> bool:
        """
        Pops all due events, applies them in strict heap order, and returns
        True if any route-affecting topology/cost changes occurred.
        """
        due_events = self.pop_due_events(current_time)
        any_route_changed = False
        for ev in due_events:
            changed = self.apply_event(ev, graph, occupied_edge_ids=occupied_edge_ids)
            if changed:
                any_route_changed = True
        return any_route_changed
