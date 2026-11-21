"""
Core data models for Smart Racing Championship.
Defines Vertex, Edge, Racer, RaceResult, ChampionshipEntry, and Event records
matching Section 3 & 4 of the specification.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Any, Dict


class VertexType(str, Enum):
    START = "Start"
    FINISH = "Finish"
    CHECKPOINT = "Checkpoint"
    INTERSECTION = "Intersection"
    FUEL_STATION = "FuelStation"
    NITRO_PICKUP = "NitroPickup"
    DEAD_END = "DeadEnd"


class EdgeStatus(str, Enum):
    OPEN = "Open"
    BLOCKED = "Blocked"
    RESTRICTED = "Restricted"


class EventType(str, Enum):
    ROAD_BLOCKAGE = "RoadBlockage"
    ROAD_CLEAR = "RoadClear"
    SHORTCUT_TOGGLE = "ShortcutToggle"
    OIL_SPILL = "OilSpill"
    OIL_SPILL_CLEAR = "OilSpillClear"
    SPEED_RESTRICTION = "SpeedRestriction"
    SPEED_RESTRICTION_CLEAR = "SpeedRestrictionClear"
    FUEL_STATION_TOGGLE = "FuelStationToggle"
    NITRO_BOOSTER = "NitroBooster"
    NITRO_BOOSTER_EXPIRE = "NitroBoosterExpire"


@dataclass
class Vertex:
    id: int
    x: float
    y: float
    type: VertexType = VertexType.INTERSECTION
    checkpointOrder: Optional[int] = None
    active: bool = True

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if isinstance(other, Vertex):
            return self.id == other.id
        return False


@dataclass
class Edge:
    id: int
    from_node: int
    to_node: int
    distance: float
    baseTime: float
    fuelCost: float
    difficulty: int = 1  # 1 (easy) to 5 (hard)
    status: EdgeStatus = EdgeStatus.OPEN
    isShortcut: bool = False
    directed: bool = False
    
    # Active temporary effects modifiers: effect_id -> dict
    active_effects: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    @property
    def effective_difficulty(self) -> int:
        base = self.difficulty
        for eff in self.active_effects.values():
            if "difficulty_penalty" in eff:
                base += eff["difficulty_penalty"]
        return max(1, min(base, 10))

    @property
    def speed_cap_multiplier(self) -> float:
        strictest = 1.0
        for eff in self.active_effects.values():
            if "speed_cap_factor" in eff:
                strictest = min(strictest, eff["speed_cap_factor"])
        return strictest

    @property
    def effective_time(self) -> float:
        if self.speed_cap_multiplier <= 0:
            return float('inf')
        return self.baseTime / self.speed_cap_multiplier


@dataclass
class Racer:
    id: int
    name: str
    isHuman: bool
    strategyType: str  # "human", "fixed_main", "shortcut_seeker", "shortest_distance"
    currentVertex: int
    fuel: float = 100.0
    nitroCharges: int = 0
    lap: int = 0
    nextCheckpoint: int = 1  # 1-indexed checkpoint order
    totalTime: float = 0.0
    isFinished: bool = False
    isDNF: bool = False
    dnfReason: Optional[str] = None
    activeNitroRemaining: float = 0.0  # seconds remaining of nitro boost
    pathHistory: list = field(default_factory=list)


@dataclass
class RaceResult:
    raceId: int
    racerId: int
    finishPosition: int
    finishTime: float
    fastestLap: float
    bonusPoints: int = 0
    pointsAwarded: int = 0
    isDNF: bool = False


@dataclass
class ChampionshipEntry:
    racerId: int
    racerName: str = ""
    totalPoints: int = 0
    wins: int = 0
    sumOfFinishPositions: int = 0
    bestFastestLap: float = float('inf')


@dataclass
class Event:
    eventId: str
    type: EventType
    triggerTime: float
    priority: int  # 1 (highest) to 6
    insertionSequence: int
    targetEdgeOrVertex: int  # edge ID or vertex ID
    duration: float = 0.0
    cancelled: bool = False
    payload: Dict[str, Any] = field(default_factory=dict)

    def __lt__(self, other: "Event") -> bool:
        # Heap comparison key: (triggerTime, priority, insertionSequence)
        if self.triggerTime != other.triggerTime:
            return self.triggerTime < other.triggerTime
        if self.priority != other.priority:
            return self.priority < other.priority
        return self.insertionSequence < other.insertionSequence
