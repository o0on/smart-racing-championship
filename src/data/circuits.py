"""
Predefined playable circuits for Smart Racing Championship.
Constructs 3 clean, non-overlapping circuit topologies meeting all Section 4.1 constraints:
- >= 10 mandatory checkpoints in strict sequential order around the main loop
- >= 2 non-crossing corner shortcuts usable between consecutive checkpoints
- Multiple intersections, cycles, and 1 clearly marked dead end per circuit
- Well-separated infield fuel stations and nitro pickups
"""

import math
from src.core.graph import TrackGraph
from src.core.models import Vertex, Edge, VertexType, EdgeStatus


def _euclid(v1: Vertex, v2: Vertex) -> int:
    return int(math.ceil(math.hypot(v1.x - v2.x, v1.y - v2.y)))


def build_monza_circuit() -> TrackGraph:
    """Circuit 1: Monza Grand Prix (Summer) - Clean counter-clockwise GP loop with corner shortcuts."""
    g = TrackGraph(name="Monza Grand Prix")

    raw_vertices = [
        Vertex(id=1, x=410, y=645, type=VertexType.START),
        Vertex(id=2, x=630, y=645, type=VertexType.CHECKPOINT, checkpointOrder=1),
        Vertex(id=3, x=830, y=645, type=VertexType.CHECKPOINT, checkpointOrder=2),
        Vertex(id=4, x=1055, y=605, type=VertexType.INTERSECTION),
        Vertex(id=5, x=1055, y=425, type=VertexType.CHECKPOINT, checkpointOrder=3),
        Vertex(id=6, x=1045, y=260, type=VertexType.CHECKPOINT, checkpointOrder=4),
        Vertex(id=7, x=890, y=115, type=VertexType.INTERSECTION),
        Vertex(id=8, x=705, y=230, type=VertexType.CHECKPOINT, checkpointOrder=5),
        Vertex(id=9, x=395, y=135, type=VertexType.CHECKPOINT, checkpointOrder=6),
        Vertex(id=10, x=135, y=140, type=VertexType.INTERSECTION),
        Vertex(id=11, x=125, y=335, type=VertexType.CHECKPOINT, checkpointOrder=7),
        Vertex(id=12, x=125, y=495, type=VertexType.CHECKPOINT, checkpointOrder=8),
        Vertex(id=13, x=135, y=625, type=VertexType.CHECKPOINT, checkpointOrder=9),
        Vertex(id=14, x=225, y=645, type=VertexType.CHECKPOINT, checkpointOrder=10),
        Vertex(id=15, x=315, y=645, type=VertexType.FINISH),

        # Dead end: Gravel trap spur
        Vertex(id=16, x=1145, y=670, type=VertexType.DEAD_END),

        # Infield pit bays & nitro turnouts
        Vertex(id=17, x=520, y=465, type=VertexType.FUEL_STATION),
        Vertex(id=18, x=515, y=345, type=VertexType.FUEL_STATION),
        Vertex(id=19, x=890, y=350, type=VertexType.NITRO_PICKUP),
        Vertex(id=20, x=290, y=415, type=VertexType.NITRO_PICKUP),
    ]
    vmap = {v.id: v for v in raw_vertices}
    for v in raw_vertices:
        g.add_vertex(v)

    raw_edges = [
        # Main perimeter loop (safe, low difficulty)
        Edge(id=1, from_node=1, to_node=2, distance=_euclid(vmap[1], vmap[2]), baseTime=3.8, fuelCost=4.5, difficulty=1),
        Edge(id=2, from_node=2, to_node=3, distance=_euclid(vmap[2], vmap[3]), baseTime=3.8, fuelCost=4.5, difficulty=1),
        Edge(id=3, from_node=3, to_node=4, distance=_euclid(vmap[3], vmap[4]), baseTime=3.9, fuelCost=4.5, difficulty=1),
        Edge(id=4, from_node=4, to_node=5, distance=_euclid(vmap[4], vmap[5]), baseTime=3.2, fuelCost=3.5, difficulty=1),
        Edge(id=5, from_node=5, to_node=6, distance=_euclid(vmap[5], vmap[6]), baseTime=2.8, fuelCost=3.5, difficulty=2),
        Edge(id=6, from_node=6, to_node=7, distance=_euclid(vmap[6], vmap[7]), baseTime=4.0, fuelCost=4.5, difficulty=1),
        Edge(id=7, from_node=7, to_node=8, distance=_euclid(vmap[7], vmap[8]), baseTime=4.6, fuelCost=5.0, difficulty=1),
        Edge(id=8, from_node=8, to_node=9, distance=_euclid(vmap[8], vmap[9]), baseTime=3.8, fuelCost=4.5, difficulty=1),
        Edge(id=9, from_node=9, to_node=10, distance=_euclid(vmap[9], vmap[10]), baseTime=4.0, fuelCost=4.5, difficulty=1),
        Edge(id=10, from_node=10, to_node=11, distance=_euclid(vmap[10], vmap[11]), baseTime=3.2, fuelCost=3.5, difficulty=1),
        Edge(id=11, from_node=11, to_node=12, distance=_euclid(vmap[11], vmap[12]), baseTime=2.6, fuelCost=3.0, difficulty=1),
        Edge(id=12, from_node=12, to_node=13, distance=_euclid(vmap[12], vmap[13]), baseTime=2.4, fuelCost=3.0, difficulty=2),
        Edge(id=13, from_node=13, to_node=14, distance=_euclid(vmap[13], vmap[14]), baseTime=2.0, fuelCost=2.5, difficulty=1),
        Edge(id=14, from_node=14, to_node=15, distance=_euclid(vmap[14], vmap[15]), baseTime=1.6, fuelCost=2.0, difficulty=1),
        Edge(id=15, from_node=15, to_node=1, distance=_euclid(vmap[15], vmap[1]), baseTime=1.5, fuelCost=1.5, difficulty=1, directed=True),

        # Dead end spur
        Edge(id=18, from_node=4, to_node=16, distance=_euclid(vmap[4], vmap[16]), baseTime=3.2, fuelCost=3.0, difficulty=1, directed=True),

        # Infield fuel pit loops
        Edge(id=19, from_node=1, to_node=17, distance=_euclid(vmap[1], vmap[17]), baseTime=3.0, fuelCost=3.0, difficulty=1),
        Edge(id=20, from_node=17, to_node=2, distance=_euclid(vmap[17], vmap[2]), baseTime=3.0, fuelCost=3.0, difficulty=1),
        Edge(id=21, from_node=8, to_node=18, distance=_euclid(vmap[8], vmap[18]), baseTime=3.0, fuelCost=3.0, difficulty=1),
        Edge(id=22, from_node=18, to_node=9, distance=_euclid(vmap[18], vmap[9]), baseTime=3.0, fuelCost=3.0, difficulty=1),

        # Nitro pickup bypasses
        Edge(id=23, from_node=5, to_node=19, distance=_euclid(vmap[5], vmap[19]), baseTime=2.2, fuelCost=3.0, difficulty=2),
        Edge(id=24, from_node=19, to_node=6, distance=_euclid(vmap[19], vmap[6]), baseTime=2.0, fuelCost=2.5, difficulty=2),
        Edge(id=25, from_node=11, to_node=20, distance=_euclid(vmap[11], vmap[20]), baseTime=2.2, fuelCost=3.0, difficulty=2),
        Edge(id=26, from_node=20, to_node=12, distance=_euclid(vmap[20], vmap[12]), baseTime=2.2, fuelCost=3.0, difficulty=2),

        # Clean non-crossing corner shortcuts
        # Shortcut 1 (CP2 -> CP3): moderate difficulty, shorter distance & faster time
        Edge(id=27, from_node=3, to_node=5, distance=_euclid(vmap[3], vmap[5]), baseTime=3.9, fuelCost=7.5, difficulty=3, isShortcut=True),
        # Shortcut 2 (CP4 -> CP5): high difficulty, fast time, longer curved distance than direct
        Edge(id=28, from_node=6, to_node=8, distance=_euclid(vmap[6], vmap[8]) + 50, baseTime=4.2, fuelCost=12.0, difficulty=5, isShortcut=True),
        # Shortcut 3 (CP6 -> CP7): high difficulty, fast time
        Edge(id=29, from_node=9, to_node=11, distance=_euclid(vmap[9], vmap[11]), baseTime=3.8, fuelCost=10.5, difficulty=4, isShortcut=True),
    ]

    for e in raw_edges:
        g.add_edge(e)

    return g


def build_alpine_circuit() -> TrackGraph:
    """Circuit 2: Alpine Valley (Winter) - Mountain pass loop with clean East hairpin and bypasses."""
    g = TrackGraph(name="Alpine Valley")

    raw_vertices = [
        Vertex(id=1, x=410, y=645, type=VertexType.START),
        Vertex(id=2, x=595, y=645, type=VertexType.CHECKPOINT, checkpointOrder=1),
        Vertex(id=3, x=820, y=645, type=VertexType.CHECKPOINT, checkpointOrder=2),
        Vertex(id=4, x=1060, y=575, type=VertexType.INTERSECTION),
        Vertex(id=5, x=940, y=425, type=VertexType.CHECKPOINT, checkpointOrder=3),
        Vertex(id=6, x=1045, y=265, type=VertexType.CHECKPOINT, checkpointOrder=4),
        Vertex(id=7, x=885, y=115, type=VertexType.INTERSECTION),
        Vertex(id=8, x=705, y=235, type=VertexType.CHECKPOINT, checkpointOrder=5),
        Vertex(id=9, x=405, y=135, type=VertexType.CHECKPOINT, checkpointOrder=6),
        Vertex(id=10, x=135, y=140, type=VertexType.INTERSECTION),
        Vertex(id=11, x=125, y=335, type=VertexType.CHECKPOINT, checkpointOrder=7),
        Vertex(id=12, x=125, y=500, type=VertexType.CHECKPOINT, checkpointOrder=8),
        Vertex(id=13, x=135, y=625, type=VertexType.CHECKPOINT, checkpointOrder=9),
        Vertex(id=14, x=225, y=645, type=VertexType.CHECKPOINT, checkpointOrder=10),
        Vertex(id=15, x=315, y=645, type=VertexType.FINISH),

        # Dead End: Cliff Overlook
        Vertex(id=16, x=1145, y=665, type=VertexType.DEAD_END),

        # Services
        Vertex(id=17, x=710, y=475, type=VertexType.FUEL_STATION),
        Vertex(id=18, x=520, y=350, type=VertexType.FUEL_STATION),
        Vertex(id=19, x=1100, y=395, type=VertexType.NITRO_PICKUP),
        Vertex(id=20, x=290, y=415, type=VertexType.NITRO_PICKUP),
    ]
    vmap = {v.id: v for v in raw_vertices}
    for v in raw_vertices:
        g.add_vertex(v)

    raw_edges = [
        Edge(id=1, from_node=1, to_node=2, distance=_euclid(vmap[1], vmap[2]), baseTime=3.6, fuelCost=4.0, difficulty=1),
        Edge(id=2, from_node=2, to_node=3, distance=_euclid(vmap[2], vmap[3]), baseTime=3.8, fuelCost=4.5, difficulty=1),
        Edge(id=3, from_node=3, to_node=4, distance=_euclid(vmap[3], vmap[4]), baseTime=4.2, fuelCost=4.5, difficulty=1),
        Edge(id=4, from_node=4, to_node=5, distance=_euclid(vmap[4], vmap[5]), baseTime=3.5, fuelCost=4.0, difficulty=2),
        Edge(id=5, from_node=5, to_node=6, distance=_euclid(vmap[5], vmap[6]), baseTime=3.4, fuelCost=4.0, difficulty=2),
        Edge(id=6, from_node=6, to_node=7, distance=_euclid(vmap[6], vmap[7]), baseTime=4.0, fuelCost=4.5, difficulty=2),
        Edge(id=7, from_node=7, to_node=8, distance=_euclid(vmap[7], vmap[8]), baseTime=3.8, fuelCost=4.5, difficulty=1),
        Edge(id=8, from_node=8, to_node=9, distance=_euclid(vmap[8], vmap[9]), baseTime=3.8, fuelCost=4.5, difficulty=1),
        Edge(id=9, from_node=9, to_node=10, distance=_euclid(vmap[9], vmap[10]), baseTime=4.2, fuelCost=4.5, difficulty=1),
        Edge(id=10, from_node=10, to_node=11, distance=_euclid(vmap[10], vmap[11]), baseTime=3.2, fuelCost=3.5, difficulty=2),
        Edge(id=11, from_node=11, to_node=12, distance=_euclid(vmap[11], vmap[12]), baseTime=2.8, fuelCost=3.0, difficulty=1),
        Edge(id=12, from_node=12, to_node=13, distance=_euclid(vmap[12], vmap[13]), baseTime=2.5, fuelCost=3.0, difficulty=2),
        Edge(id=13, from_node=13, to_node=14, distance=_euclid(vmap[13], vmap[14]), baseTime=1.9, fuelCost=2.5, difficulty=1),
        Edge(id=14, from_node=14, to_node=15, distance=_euclid(vmap[14], vmap[15]), baseTime=1.6, fuelCost=2.0, difficulty=1),
        Edge(id=15, from_node=15, to_node=1, distance=_euclid(vmap[15], vmap[1]), baseTime=1.5, fuelCost=1.5, difficulty=1, directed=True),

        # Dead end
        Edge(id=18, from_node=4, to_node=16, distance=_euclid(vmap[4], vmap[16]), baseTime=3.0, fuelCost=3.0, difficulty=2, directed=True),

        # Services
        Edge(id=19, from_node=2, to_node=17, distance=_euclid(vmap[2], vmap[17]), baseTime=3.0, fuelCost=3.0, difficulty=1),
        Edge(id=20, from_node=17, to_node=3, distance=_euclid(vmap[17], vmap[3]), baseTime=3.0, fuelCost=3.0, difficulty=1),
        Edge(id=21, from_node=8, to_node=18, distance=_euclid(vmap[8], vmap[18]), baseTime=3.0, fuelCost=3.0, difficulty=1),
        Edge(id=22, from_node=18, to_node=9, distance=_euclid(vmap[18], vmap[9]), baseTime=3.0, fuelCost=3.0, difficulty=1),

        # Nitro bypasses
        Edge(id=23, from_node=5, to_node=19, distance=_euclid(vmap[5], vmap[19]), baseTime=2.2, fuelCost=3.0, difficulty=2),
        Edge(id=24, from_node=19, to_node=6, distance=_euclid(vmap[19], vmap[6]), baseTime=2.2, fuelCost=3.0, difficulty=2),
        Edge(id=25, from_node=11, to_node=20, distance=_euclid(vmap[11], vmap[20]), baseTime=2.2, fuelCost=3.0, difficulty=2),
        Edge(id=26, from_node=20, to_node=12, distance=_euclid(vmap[20], vmap[12]), baseTime=2.2, fuelCost=3.0, difficulty=2),

        # Clean non-crossing shortcuts
        Edge(id=27, from_node=3, to_node=5, distance=_euclid(vmap[3], vmap[5]), baseTime=3.8, fuelCost=7.5, difficulty=3, isShortcut=True),
        Edge(id=28, from_node=6, to_node=8, distance=_euclid(vmap[6], vmap[8]) + 45, baseTime=4.0, fuelCost=11.5, difficulty=5, isShortcut=True),
        Edge(id=29, from_node=9, to_node=11, distance=_euclid(vmap[9], vmap[11]), baseTime=3.8, fuelCost=10.5, difficulty=4, isShortcut=True),
    ]

    for e in raw_edges:
        g.add_edge(e)

    return g


def build_cyber_circuit() -> TrackGraph:
    """Circuit 3: Cyber City Grid (Highway) - Clean orthogonal coastal bridge grid with express ramps."""
    g = TrackGraph(name="Cyber City Grid")

    raw_vertices = [
        Vertex(id=1, x=415, y=645, type=VertexType.START),
        Vertex(id=2, x=635, y=645, type=VertexType.CHECKPOINT, checkpointOrder=1),
        Vertex(id=3, x=855, y=645, type=VertexType.CHECKPOINT, checkpointOrder=2),
        Vertex(id=4, x=1065, y=645, type=VertexType.INTERSECTION),
        Vertex(id=5, x=1065, y=455, type=VertexType.CHECKPOINT, checkpointOrder=3),
        Vertex(id=6, x=1065, y=280, type=VertexType.CHECKPOINT, checkpointOrder=4),
        Vertex(id=7, x=845, y=280, type=VertexType.INTERSECTION),
        Vertex(id=8, x=845, y=125, type=VertexType.CHECKPOINT, checkpointOrder=5),
        Vertex(id=9, x=395, y=125, type=VertexType.CHECKPOINT, checkpointOrder=6),
        Vertex(id=10, x=125, y=125, type=VertexType.INTERSECTION),
        Vertex(id=11, x=125, y=335, type=VertexType.CHECKPOINT, checkpointOrder=7),
        Vertex(id=12, x=125, y=500, type=VertexType.CHECKPOINT, checkpointOrder=8),
        Vertex(id=13, x=125, y=645, type=VertexType.CHECKPOINT, checkpointOrder=9),
        Vertex(id=14, x=220, y=645, type=VertexType.CHECKPOINT, checkpointOrder=10),
        Vertex(id=15, x=315, y=645, type=VertexType.FINISH),

        # Dead end: Unfinished highway ramp
        Vertex(id=16, x=1155, y=645, type=VertexType.DEAD_END),

        # Services
        Vertex(id=17, x=525, y=475, type=VertexType.FUEL_STATION),
        Vertex(id=18, x=620, y=295, type=VertexType.FUEL_STATION),
        Vertex(id=19, x=920, y=375, type=VertexType.NITRO_PICKUP),
        Vertex(id=20, x=285, y=415, type=VertexType.NITRO_PICKUP),
    ]
    vmap = {v.id: v for v in raw_vertices}
    for v in raw_vertices:
        g.add_vertex(v)

    raw_edges = [
        Edge(id=1, from_node=1, to_node=2, distance=_euclid(vmap[1], vmap[2]), baseTime=4.0, fuelCost=4.5, difficulty=1),
        Edge(id=2, from_node=2, to_node=3, distance=_euclid(vmap[2], vmap[3]), baseTime=4.0, fuelCost=4.5, difficulty=1),
        Edge(id=3, from_node=3, to_node=4, distance=_euclid(vmap[3], vmap[4]), baseTime=4.0, fuelCost=4.5, difficulty=1),
        Edge(id=4, from_node=4, to_node=5, distance=_euclid(vmap[4], vmap[5]), baseTime=3.6, fuelCost=4.0, difficulty=1),
        Edge(id=5, from_node=5, to_node=6, distance=_euclid(vmap[5], vmap[6]), baseTime=3.4, fuelCost=4.0, difficulty=2),
        Edge(id=6, from_node=6, to_node=7, distance=_euclid(vmap[6], vmap[7]), baseTime=3.8, fuelCost=4.5, difficulty=1),
        Edge(id=7, from_node=7, to_node=8, distance=_euclid(vmap[7], vmap[8]), baseTime=2.4, fuelCost=3.0, difficulty=1),
        Edge(id=8, from_node=8, to_node=9, distance=_euclid(vmap[8], vmap[9]), baseTime=6.2, fuelCost=6.0, difficulty=1),
        Edge(id=9, from_node=9, to_node=10, distance=_euclid(vmap[9], vmap[10]), baseTime=4.4, fuelCost=4.5, difficulty=1),
        Edge(id=10, from_node=10, to_node=11, distance=_euclid(vmap[10], vmap[11]), baseTime=3.8, fuelCost=4.0, difficulty=1),
        Edge(id=11, from_node=11, to_node=12, distance=_euclid(vmap[11], vmap[12]), baseTime=2.8, fuelCost=3.0, difficulty=1),
        Edge(id=12, from_node=12, to_node=13, distance=_euclid(vmap[12], vmap[13]), baseTime=2.8, fuelCost=3.0, difficulty=2),
        Edge(id=13, from_node=13, to_node=14, distance=_euclid(vmap[13], vmap[14]), baseTime=1.8, fuelCost=2.0, difficulty=1),
        Edge(id=14, from_node=14, to_node=15, distance=_euclid(vmap[14], vmap[15]), baseTime=1.8, fuelCost=2.0, difficulty=1),
        Edge(id=15, from_node=15, to_node=1, distance=_euclid(vmap[15], vmap[1]), baseTime=1.6, fuelCost=1.5, difficulty=1, directed=True),

        # Dead end
        Edge(id=18, from_node=4, to_node=16, distance=_euclid(vmap[4], vmap[16]), baseTime=2.2, fuelCost=2.5, difficulty=1, directed=True),

        # Services
        Edge(id=19, from_node=1, to_node=17, distance=_euclid(vmap[1], vmap[17]), baseTime=3.0, fuelCost=3.0, difficulty=1),
        Edge(id=20, from_node=17, to_node=2, distance=_euclid(vmap[17], vmap[2]), baseTime=3.0, fuelCost=3.0, difficulty=1),
        Edge(id=21, from_node=8, to_node=18, distance=_euclid(vmap[8], vmap[18]), baseTime=3.6, fuelCost=3.5, difficulty=1),
        Edge(id=22, from_node=18, to_node=9, distance=_euclid(vmap[18], vmap[9]), baseTime=3.6, fuelCost=3.5, difficulty=1),

        # Nitro
        Edge(id=23, from_node=5, to_node=19, distance=_euclid(vmap[5], vmap[19]), baseTime=2.2, fuelCost=3.0, difficulty=2),
        Edge(id=24, from_node=19, to_node=6, distance=_euclid(vmap[19], vmap[6]), baseTime=2.2, fuelCost=3.0, difficulty=2),
        Edge(id=25, from_node=11, to_node=20, distance=_euclid(vmap[11], vmap[20]), baseTime=2.2, fuelCost=3.0, difficulty=2),
        Edge(id=26, from_node=20, to_node=12, distance=_euclid(vmap[20], vmap[12]), baseTime=2.2, fuelCost=3.0, difficulty=2),

        # Clean express ramps (non-crossing diagonal shortcuts)
        Edge(id=27, from_node=3, to_node=5, distance=_euclid(vmap[3], vmap[5]), baseTime=3.8, fuelCost=7.5, difficulty=3, isShortcut=True),
        Edge(id=28, from_node=6, to_node=8, distance=_euclid(vmap[6], vmap[8]) + 45, baseTime=3.4, fuelCost=11.0, difficulty=5, isShortcut=True),
        Edge(id=29, from_node=9, to_node=11, distance=_euclid(vmap[9], vmap[11]), baseTime=3.9, fuelCost=10.5, difficulty=4, isShortcut=True),
    ]

    for e in raw_edges:
        g.add_edge(e)

    return g
