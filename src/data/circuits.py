"""
Predefined playable circuits for Smart Racing Championship.
Constructs 3 distinct topologies meeting all Section 4.1 constraints:
- >= 10 mandatory checkpoints in strict order
- >= 2 shortcuts
- Intersections, alternative paths, >= 1 cycle, and >= 1 dead end
- Fuel stations and nitro pickups
"""

from src.core.graph import TrackGraph
from src.core.models import Vertex, Edge, VertexType, EdgeStatus


def build_monza_circuit() -> TrackGraph:
    """Circuit 1: Monza Loop - Fast, flowing GP track with chicanes and high-risk shortcuts."""
    g = TrackGraph(name="Monza Grand Prix")

    # Vertices (x, y) coordinates on a 1200x800 canvas
    raw_vertices = [
        # Start / Lap Gate
        Vertex(id=1, x=200, y=700, type=VertexType.START),
        Vertex(id=2, x=450, y=700, type=VertexType.CHECKPOINT, checkpointOrder=1),
        Vertex(id=3, x=750, y=700, type=VertexType.CHECKPOINT, checkpointOrder=2),
        Vertex(id=4, x=1000, y=650, type=VertexType.INTERSECTION),
        Vertex(id=5, x=1050, y=500, type=VertexType.CHECKPOINT, checkpointOrder=3),
        Vertex(id=6, x=1000, y=300, type=VertexType.CHECKPOINT, checkpointOrder=4),
        Vertex(id=7, x=800, y=150, type=VertexType.INTERSECTION),
        Vertex(id=8, x=600, y=150, type=VertexType.CHECKPOINT, checkpointOrder=5),
        Vertex(id=9, x=400, y=150, type=VertexType.CHECKPOINT, checkpointOrder=6),
        Vertex(id=10, x=180, y=250, type=VertexType.INTERSECTION),
        Vertex(id=11, x=150, y=420, type=VertexType.CHECKPOINT, checkpointOrder=7),
        Vertex(id=12, x=250, y=480, type=VertexType.CHECKPOINT, checkpointOrder=8),
        Vertex(id=13, x=380, y=520, type=VertexType.CHECKPOINT, checkpointOrder=9),
        Vertex(id=14, x=200, y=600, type=VertexType.CHECKPOINT, checkpointOrder=10),
        Vertex(id=15, x=150, y=680, type=VertexType.FINISH),
        
        # Dead end vertex (Gravel Trap / Closed Old Pit)
        Vertex(id=16, x=1150, y=720, type=VertexType.DEAD_END),

        # Service vertices
        Vertex(id=17, x=600, y=650, type=VertexType.FUEL_STATION),
        Vertex(id=18, x=500, y=220, type=VertexType.FUEL_STATION),
        Vertex(id=19, x=900, y=400, type=VertexType.NITRO_PICKUP),
        Vertex(id=20, x=300, y=350, type=VertexType.NITRO_PICKUP),
    ]

    for v in raw_vertices:
        g.add_vertex(v)

    raw_edges = [
        # Main perimeter route
        Edge(id=1, from_node=1, to_node=2, distance=250, baseTime=5.0, fuelCost=8.0, difficulty=1),
        Edge(id=2, from_node=2, to_node=3, distance=300, baseTime=6.0, fuelCost=9.0, difficulty=1),
        Edge(id=3, from_node=3, to_node=4, distance=255, baseTime=5.1, fuelCost=8.5, difficulty=2),
        Edge(id=4, from_node=4, to_node=5, distance=158, baseTime=3.2, fuelCost=5.0, difficulty=2),
        Edge(id=5, from_node=5, to_node=6, distance=206, baseTime=4.1, fuelCost=6.5, difficulty=2),
        Edge(id=6, from_node=6, to_node=7, distance=250, baseTime=5.0, fuelCost=8.0, difficulty=2),
        Edge(id=7, from_node=7, to_node=8, distance=200, baseTime=4.0, fuelCost=6.0, difficulty=1),
        Edge(id=8, from_node=8, to_node=9, distance=200, baseTime=4.0, fuelCost=6.0, difficulty=1),
        Edge(id=9, from_node=9, to_node=10, distance=242, baseTime=4.8, fuelCost=7.5, difficulty=3),
        Edge(id=10, from_node=10, to_node=11, distance=173, baseTime=3.5, fuelCost=5.5, difficulty=2),
        Edge(id=11, from_node=11, to_node=12, distance=117, baseTime=2.5, fuelCost=4.0, difficulty=2),
        Edge(id=12, from_node=12, to_node=13, distance=136, baseTime=2.8, fuelCost=4.5, difficulty=2),
        Edge(id=13, from_node=13, to_node=14, distance=197, baseTime=4.0, fuelCost=6.0, difficulty=2),
        Edge(id=14, from_node=14, to_node=15, distance=94, baseTime=2.0, fuelCost=3.0, difficulty=1),
        Edge(id=15, from_node=15, to_node=1, distance=54, baseTime=1.0, fuelCost=1.5, difficulty=1), # Lap return

        # Shortcut 1: Cut through infield (4 -> 8)
        Edge(id=16, from_node=4, to_node=8, distance=350, baseTime=5.2, fuelCost=15.0, difficulty=4, isShortcut=True),
        # Shortcut 2: Infield bypass (9 -> 13)
        Edge(id=17, from_node=9, to_node=13, distance=370, baseTime=5.5, fuelCost=16.0, difficulty=4, isShortcut=True),

        # Dead End connection (one-way into dead end)
        Edge(id=18, from_node=4, to_node=16, distance=165, baseTime=4.0, fuelCost=5.0, difficulty=1, directed=True),

        # Service routes (Fuel stations & Nitro)
        Edge(id=19, from_node=2, to_node=17, distance=158, baseTime=3.5, fuelCost=4.0, difficulty=1),
        Edge(id=20, from_node=17, to_node=3, distance=158, baseTime=3.5, fuelCost=4.0, difficulty=1),
        Edge(id=21, from_node=8, to_node=18, distance=122, baseTime=2.8, fuelCost=3.5, difficulty=1),
        Edge(id=22, from_node=18, to_node=9, distance=122, baseTime=2.8, fuelCost=3.5, difficulty=1),

        # Nitro connections
        Edge(id=23, from_node=5, to_node=19, distance=180, baseTime=3.0, fuelCost=5.0, difficulty=3),
        Edge(id=24, from_node=19, to_node=6, distance=141, baseTime=2.5, fuelCost=4.0, difficulty=3),
        Edge(id=25, from_node=10, to_node=20, distance=156, baseTime=3.0, fuelCost=4.5, difficulty=3),
        Edge(id=26, from_node=20, to_node=12, distance=139, baseTime=2.8, fuelCost=4.0, difficulty=3),
    ]

    for e in raw_edges:
        g.add_edge(e)

    return g


def build_alpine_circuit() -> TrackGraph:
    """Circuit 2: Alpine Valley - Winding mountain terrain with steep shortcuts and hazardous drops."""
    g = TrackGraph(name="Alpine Valley")

    raw_vertices = [
        Vertex(id=1, x=150, y=650, type=VertexType.START),
        Vertex(id=2, x=350, y=650, type=VertexType.CHECKPOINT, checkpointOrder=1),
        Vertex(id=3, x=550, y=600, type=VertexType.CHECKPOINT, checkpointOrder=2),
        Vertex(id=4, x=750, y=650, type=VertexType.INTERSECTION),
        Vertex(id=5, x=950, y=600, type=VertexType.CHECKPOINT, checkpointOrder=3),
        Vertex(id=6, x=1050, y=450, type=VertexType.CHECKPOINT, checkpointOrder=4),
        Vertex(id=7, x=950, y=280, type=VertexType.INTERSECTION),
        Vertex(id=8, x=750, y=250, type=VertexType.CHECKPOINT, checkpointOrder=5),
        Vertex(id=9, x=550, y=280, type=VertexType.CHECKPOINT, checkpointOrder=6),
        Vertex(id=10, x=350, y=250, type=VertexType.INTERSECTION),
        Vertex(id=11, x=200, y=350, type=VertexType.CHECKPOINT, checkpointOrder=7),
        Vertex(id=12, x=350, y=450, type=VertexType.CHECKPOINT, checkpointOrder=8),
        Vertex(id=13, x=500, y=450, type=VertexType.CHECKPOINT, checkpointOrder=9),
        Vertex(id=14, x=250, y=550, type=VertexType.CHECKPOINT, checkpointOrder=10),
        Vertex(id=15, x=150, y=580, type=VertexType.FINISH),

        # Dead End: Cliff Overlook
        Vertex(id=16, x=1120, y=220, type=VertexType.DEAD_END),

        # Services
        Vertex(id=17, x=650, y=700, type=VertexType.FUEL_STATION),
        Vertex(id=18, x=450, y=180, type=VertexType.FUEL_STATION),
        Vertex(id=19, x=850, y=450, type=VertexType.NITRO_PICKUP),
        Vertex(id=20, x=300, y=320, type=VertexType.NITRO_PICKUP),
    ]

    for v in raw_vertices:
        g.add_vertex(v)

    raw_edges = [
        Edge(id=1, from_node=1, to_node=2, distance=200, baseTime=4.0, fuelCost=6.0, difficulty=1),
        Edge(id=2, from_node=2, to_node=3, distance=206, baseTime=4.2, fuelCost=7.0, difficulty=2),
        Edge(id=3, from_node=3, to_node=4, distance=206, baseTime=4.2, fuelCost=7.0, difficulty=2),
        Edge(id=4, from_node=4, to_node=5, distance=206, baseTime=4.2, fuelCost=7.0, difficulty=2),
        Edge(id=5, from_node=5, to_node=6, distance=180, baseTime=3.8, fuelCost=6.5, difficulty=3),
        Edge(id=6, from_node=6, to_node=7, distance=197, baseTime=4.0, fuelCost=6.5, difficulty=3),
        Edge(id=7, from_node=7, to_node=8, distance=202, baseTime=4.1, fuelCost=7.0, difficulty=2),
        Edge(id=8, from_node=8, to_node=9, distance=202, baseTime=4.1, fuelCost=7.0, difficulty=2),
        Edge(id=9, from_node=9, to_node=10, distance=202, baseTime=4.1, fuelCost=7.0, difficulty=2),
        Edge(id=10, from_node=10, to_node=11, distance=180, baseTime=3.8, fuelCost=6.0, difficulty=3),
        Edge(id=11, from_node=11, to_node=12, distance=180, baseTime=3.8, fuelCost=6.0, difficulty=2),
        Edge(id=12, from_node=12, to_node=13, distance=150, baseTime=3.0, fuelCost=5.0, difficulty=2),
        Edge(id=13, from_node=13, to_node=14, distance=269, baseTime=5.5, fuelCost=8.5, difficulty=3),
        Edge(id=14, from_node=14, to_node=15, distance=104, baseTime=2.2, fuelCost=3.5, difficulty=1),
        Edge(id=15, from_node=15, to_node=1, distance=70, baseTime=1.5, fuelCost=2.0, difficulty=1),

        # Shortcut 1: Mountain ridge pass (4 -> 8)
        Edge(id=16, from_node=4, to_node=8, distance=400, baseTime=6.0, fuelCost=18.0, difficulty=5, isShortcut=True),
        # Shortcut 2: Valley trench (9 -> 13)
        Edge(id=17, from_node=9, to_node=13, distance=177, baseTime=3.0, fuelCost=9.0, difficulty=4, isShortcut=True),

        # Dead end
        Edge(id=18, from_node=7, to_node=16, distance=180, baseTime=4.0, fuelCost=5.0, difficulty=2, directed=True),

        # Services
        Edge(id=19, from_node=3, to_node=17, distance=141, baseTime=3.0, fuelCost=4.0, difficulty=1),
        Edge(id=20, from_node=17, to_node=4, distance=112, baseTime=2.5, fuelCost=3.5, difficulty=1),
        Edge(id=21, from_node=9, to_node=18, distance=141, baseTime=3.0, fuelCost=4.0, difficulty=1),
        Edge(id=22, from_node=18, to_node=10, distance=122, baseTime=2.5, fuelCost=3.5, difficulty=1),

        # Nitro
        Edge(id=23, from_node=6, to_node=19, distance=200, baseTime=3.5, fuelCost=5.5, difficulty=3),
        Edge(id=24, from_node=19, to_node=7, distance=200, baseTime=3.5, fuelCost=5.5, difficulty=3),
        Edge(id=25, from_node=10, to_node=20, distance=86, baseTime=1.8, fuelCost=2.5, difficulty=2),
        Edge(id=26, from_node=20, to_node=11, distance=104, baseTime=2.2, fuelCost=3.0, difficulty=2),
    ]

    for e in raw_edges:
        g.add_edge(e)

    return g


def build_cyber_circuit() -> TrackGraph:
    """Circuit 3: Cyber City Grid - Dense urban street network with expressway ramps and alley shortcuts."""
    g = TrackGraph(name="Cyber City Grid")

    raw_vertices = [
        Vertex(id=1, x=150, y=700, type=VertexType.START),
        Vertex(id=2, x=400, y=700, type=VertexType.CHECKPOINT, checkpointOrder=1),
        Vertex(id=3, x=700, y=700, type=VertexType.CHECKPOINT, checkpointOrder=2),
        Vertex(id=4, x=1000, y=700, type=VertexType.INTERSECTION),
        Vertex(id=5, x=1000, y=500, type=VertexType.CHECKPOINT, checkpointOrder=3),
        Vertex(id=6, x=1000, y=300, type=VertexType.CHECKPOINT, checkpointOrder=4),
        Vertex(id=7, x=1000, y=150, type=VertexType.INTERSECTION),
        Vertex(id=8, x=700, y=150, type=VertexType.CHECKPOINT, checkpointOrder=5),
        Vertex(id=9, x=400, y=150, type=VertexType.CHECKPOINT, checkpointOrder=6),
        Vertex(id=10, x=150, y=150, type=VertexType.INTERSECTION),
        Vertex(id=11, x=150, y=350, type=VertexType.CHECKPOINT, checkpointOrder=7),
        Vertex(id=12, x=400, y=400, type=VertexType.CHECKPOINT, checkpointOrder=8),
        Vertex(id=13, x=650, y=450, type=VertexType.CHECKPOINT, checkpointOrder=9),
        Vertex(id=14, x=250, y=550, type=VertexType.CHECKPOINT, checkpointOrder=10),
        Vertex(id=15, x=150, y=620, type=VertexType.FINISH),

        # Dead end: Blocked Alleyway
        Vertex(id=16, x=1150, y=150, type=VertexType.DEAD_END),

        # Services
        Vertex(id=17, x=550, y=750, type=VertexType.FUEL_STATION),
        Vertex(id=18, x=550, y=100, type=VertexType.FUEL_STATION),
        Vertex(id=19, x=850, y=300, type=VertexType.NITRO_PICKUP),
        Vertex(id=20, x=250, y=250, type=VertexType.NITRO_PICKUP),
    ]

    for v in raw_vertices:
        g.add_vertex(v)

    raw_edges = [
        Edge(id=1, from_node=1, to_node=2, distance=250, baseTime=5.0, fuelCost=7.0, difficulty=1),
        Edge(id=2, from_node=2, to_node=3, distance=300, baseTime=6.0, fuelCost=8.5, difficulty=1),
        Edge(id=3, from_node=3, to_node=4, distance=300, baseTime=6.0, fuelCost=8.5, difficulty=1),
        Edge(id=4, from_node=4, to_node=5, distance=200, baseTime=4.0, fuelCost=6.0, difficulty=2),
        Edge(id=5, from_node=5, to_node=6, distance=200, baseTime=4.0, fuelCost=6.0, difficulty=2),
        Edge(id=6, from_node=6, to_node=7, distance=150, baseTime=3.0, fuelCost=4.5, difficulty=2),
        Edge(id=7, from_node=7, to_node=8, distance=300, baseTime=6.0, fuelCost=8.5, difficulty=1),
        Edge(id=8, from_node=8, to_node=9, distance=300, baseTime=6.0, fuelCost=8.5, difficulty=1),
        Edge(id=9, from_node=9, to_node=10, distance=250, baseTime=5.0, fuelCost=7.0, difficulty=2),
        Edge(id=10, from_node=10, to_node=11, distance=200, baseTime=4.0, fuelCost=6.0, difficulty=2),
        Edge(id=11, from_node=11, to_node=12, distance=255, baseTime=5.0, fuelCost=7.5, difficulty=2),
        Edge(id=12, from_node=12, to_node=13, distance=255, baseTime=5.0, fuelCost=7.5, difficulty=2),
        Edge(id=13, from_node=13, to_node=14, distance=412, baseTime=8.0, fuelCost=12.0, difficulty=3),
        Edge(id=14, from_node=14, to_node=15, distance=122, baseTime=2.5, fuelCost=3.5, difficulty=1),
        Edge(id=15, from_node=15, to_node=1, distance=80, baseTime=1.6, fuelCost=2.5, difficulty=1),

        # Shortcut 1: Skyway bypass (4 -> 8)
        Edge(id=16, from_node=4, to_node=8, distance=626, baseTime=7.0, fuelCost=22.0, difficulty=4, isShortcut=True),
        # Shortcut 2: Sub-level tunnel (9 -> 13)
        Edge(id=17, from_node=9, to_node=13, distance=390, baseTime=5.0, fuelCost=15.0, difficulty=4, isShortcut=True),

        # Dead end
        Edge(id=18, from_node=7, to_node=16, distance=150, baseTime=3.0, fuelCost=4.0, difficulty=1, directed=True),

        # Services
        Edge(id=19, from_node=2, to_node=17, distance=158, baseTime=3.2, fuelCost=4.0, difficulty=1),
        Edge(id=20, from_node=17, to_node=3, distance=158, baseTime=3.2, fuelCost=4.0, difficulty=1),
        Edge(id=21, from_node=8, to_node=18, distance=158, baseTime=3.2, fuelCost=4.0, difficulty=1),
        Edge(id=22, from_node=18, to_node=9, distance=158, baseTime=3.2, fuelCost=4.0, difficulty=1),

        # Nitro
        Edge(id=23, from_node=5, to_node=19, distance=250, baseTime=4.0, fuelCost=6.0, difficulty=3),
        Edge(id=24, from_node=19, to_node=6, distance=150, baseTime=2.5, fuelCost=4.0, difficulty=3),
        Edge(id=25, from_node=10, to_node=20, distance=141, baseTime=2.5, fuelCost=3.5, difficulty=2),
        Edge(id=26, from_node=20, to_node=11, distance=141, baseTime=2.5, fuelCost=3.5, difficulty=2),
    ]

    for e in raw_edges:
        g.add_edge(e)

    return g
