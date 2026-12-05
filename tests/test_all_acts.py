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


def test_car_sprite_loading_and_rendering():
    import math
    import pygame
    from src.ui.renderer import TrackRenderer, CAR_DISPLAY_SIZE

    pygame.init()
    renderer = TrackRenderer()
    assert len(renderer.car_sprites) >= 4
    for frames in renderer.car_sprites:
        assert len(frames) == 8
        assert frames[0].get_size() == (CAR_DISPLAY_SIZE, CAR_DISPLAY_SIZE)

    surf = pygame.Surface((200, 200), pygame.SRCALPHA)
    for idx in range(4):
        renderer.draw_car(surf, 100, 100, heading_angle=idx * (math.pi / 4), racer_idx=idx, nitro_active=(idx == 0))


def test_level_theme_assets_and_track_rendering():
    import pygame
    from src.data.circuits import build_alpine_circuit, build_cyber_circuit
    from src.ui.renderer import TrackRenderer

    pygame.init()
    renderer = TrackRenderer()
    assert set(renderer.level_themes.keys()) == {"summer", "winter", "desert", "highway"}
    assert len(renderer.misc_props) == 8

    surf = pygame.Surface((1200, 800))
    for builder in (build_monza_circuit, build_alpine_circuit, build_cyber_circuit):
        g = builder()
        renderer.draw_graph(surf, g, highlight_path=[1, 2, 3])


def test_racers_diverge_and_finish_with_distinct_times():
    g = build_monza_circuit()
    racers = [
        Racer(id=1, name="Player 1", isHuman=True, strategyType="Balanced", currentVertex=1),
        Racer(id=2, name="Rival Alpha", isHuman=False, strategyType="fixed_main", currentVertex=1),
        Racer(id=3, name="Rival Beta", isHuman=False, strategyType="shortcut_seeker", currentVertex=1),
        Racer(id=4, name="Rival Gamma", isHuman=False, strategyType="shortest_distance", currentVertex=1),
    ]
    eq = EventQueue()
    eq.schedule("block_1", EventType.ROAD_BLOCKAGE, trigger_time=8.0, priority=1, target=5, duration=15.0)
    eq.schedule("oil_1", EventType.OIL_SPILL, trigger_time=14.0, priority=3, target=8, duration=18.0)
    eq.schedule("sc_toggle", EventType.SHORTCUT_TOGGLE, trigger_time=20.0, priority=2, target=27)
    eng = RaceEngine(g, racers, total_laps=2, event_queue=eq)
    for _ in range(4000):
        eng.update(0.1)
        if eng.is_race_over:
            break

    assert eng.is_race_over
    assert all(r.isFinished for r in racers)
    # Racers should not all share identical finish times or paths
    finish_times = {round(r.totalTime, 2) for r in racers}
    unique_paths = {tuple(r.pathHistory) for r in racers}
    assert len(finish_times) >= 3
    assert len(unique_paths) >= 3


def test_track_explorer_circuit_and_dfs_paths():
    import pygame
    from src.ui.renderer import TrackRenderer
    from src.ui.theme import PixelUI
    from src.ui.screens.track_explorer import TrackExplorerScreen

    pygame.display.init()
    ui = PixelUI()
    g = build_monza_circuit()
    te = TrackExplorerScreen(g, TrackRenderer(ui.font, ui.small_font), lambda: None, ui.font, ui.small_font, ui=ui)

    # Circuit mode A* visits all 10 checkpoints, not a 1-hop straight line
    assert len(te.highlighted_path) > 10
    assert te.highlighted_path[0] == 1 and te.highlighted_path[-1] == 15

    # Switching to Speed preset takes shortcuts (fewer hops than Balanced/Safety)
    te.selected_preset = "Speed"
    te.run_analysis()
    speed_path = list(te.highlighted_path)
    te.selected_preset = "Safety"
    te.run_analysis()
    safety_path = list(te.highlighted_path)
    assert speed_path != safety_path

    # DFS in Point-to-Point mode follows valid graph edges (not direct [start, goal] straight line)
    te.route_mode = "Point-to-Point"
    te.selected_algo = "DFS"
    te.start_id = 1
    te.goal_id = 8
    te.run_analysis()
    assert len(te.highlighted_path) > 2
    for i in range(len(te.highlighted_path) - 1):
        u, v = te.highlighted_path[i], te.highlighted_path[i + 1]
        neighbors = [nbr for nbr, _ in g.get_outgoing_edges(u, include_blocked=False)]
        assert v in neighbors


def test_algorithm_lab_all_algorithms_have_steps():
    import pygame
    from src.ui.renderer import TrackRenderer
    from src.ui.theme import PixelUI
    from src.ui.screens.algorithm_lab import AlgorithmLabScreen

    pygame.display.init()
    ui = PixelUI()
    lab = AlgorithmLabScreen(build_monza_circuit(), TrackRenderer(ui.font, ui.small_font), lambda: None, ui.font, ui.small_font, ui=ui)

    for idx, name in enumerate(lab.algos):
        lab.current_algo_idx = idx
        lab.prepare_algorithm_steps()
        assert len(lab.steps) >= 1, f"{name} produced no steps"


def test_pixel_ui_assets_and_all_screens():
    import pygame
    from src.ui.renderer import TrackRenderer
    from src.ui.theme import PixelUI
    from src.ui.screens.main_menu import MainMenuScreen
    from src.ui.screens.track_explorer import TrackExplorerScreen
    from src.ui.screens.racing_screen import RacingScreen
    from src.ui.screens.algorithm_lab import AlgorithmLabScreen
    from src.ui.screens.dashboard import DashboardScreen
    from src.simulation.championship import ChampionshipManager

    pygame.display.init()
    pygame.font.init()
    surf = pygame.Surface((1920, 1200))
    ui = PixelUI()
    big_font = ui.title_font
    font = ui.font
    small_font = ui.small_font

    assert ui.ram_sheet is not None
    assert ui.fuel_tank_bg is not None
    assert ui.fuel_bar_fill is not None
    assert len(ui.speed_digits) == 10
    assert len(ui.progress_cars) == 4
    assert ui.player_arrow is not None
    assert ui.title_font.atlas is not None
    assert ui.font.atlas is not None
    assert ui.small_font.atlas is not None
    assert ("gold", "normal") in ui.button_surfaces
    assert ("dark", "normal") in ui.button_surfaces
    assert "dark" in ui.panel_surfaces

    renderer = TrackRenderer(font, small_font)
    g = build_monza_circuit()
    racers = [
        Racer(id=1, name="Player 1", isHuman=True, strategyType="Balanced", currentVertex=1),
        Racer(id=2, name="Rival Alpha", isHuman=False, strategyType="fixed_main", currentVertex=1),
    ]
    champ = ChampionshipManager(racers)

    mm = MainMenuScreen(lambda a, p: None, font, big_font, ui=ui, renderer=renderer)
    te = TrackExplorerScreen(g, renderer, lambda: None, font, small_font, ui=ui)
    rs = RacingScreen(g, renderer, lambda r: None, lambda: None, font, small_font, ui=ui)
    al = AlgorithmLabScreen(g, renderer, lambda: None, font, small_font, ui=ui)
    db = DashboardScreen(champ, lambda: None, lambda: None, font, big_font, small_font, ui=ui)

    # Verify zero button text clipping across all screens on both 1280x800 and 1920x1200
    for screen_w, screen_h in [(1280, 800), (1920, 1200)]:
        test_surf = pygame.Surface((screen_w, screen_h))
        mm.render(test_surf)
        te.render(test_surf)
        rs.render(test_surf)
        al.render(test_surf)
        db.render(test_surf)

        for idx, (lbl, _, _, icon) in enumerate(mm.buttons):
            rect = mm._get_button_rect(idx, (screen_w, screen_h))
            assert ui.measure_button_width(lbl, font, icon, pad_x=24) <= rect.width

        for r in al._toolbar_rects():
            assert r.right <= screen_w - 18

        _, circ_r, mode_r, pres_r, algo_rs = te._toolbar_rects()
        assert pres_r.right <= screen_w - 18
        assert algo_rs[-1][1].right <= screen_w - 18


def test_blockade_prevented_when_cars_on_edge():
    g = build_monza_circuit()
    r1 = Racer(id=1, name="Player", isHuman=True, strategyType="Balanced", currentVertex=1)
    engine = RaceEngine(g, [r1], total_laps=1)

    # Advance simulation so the car enters its first edge (edge 1->2, id=1)
    engine.update(0.2)
    state = engine.states[1]
    occupied_edge_id = state.current_edge_id
    assert occupied_edge_id is not None
    assert state.progress_on_edge > 0.0
    assert occupied_edge_id in engine.get_occupied_edge_ids()

    # Schedule an immediate ROAD_BLOCKAGE on that occupied edge -> should NOT block it
    engine.event_queue.schedule(
        "block_occupied",
        EventType.ROAD_BLOCKAGE,
        trigger_time=engine.sim_time + 0.05,
        priority=1,
        target=occupied_edge_id,
        duration=10.0,
    )
    engine.update(0.1)
    assert g.get_edge(occupied_edge_id).status == EdgeStatus.OPEN
    # No clear event should be queued when the blockade was rejected
    assert engine.event_queue.peek_next_trigger_time() is None

    # Occupied edge must also reject SHORTCUT_TOGGLE (OPEN -> BLOCKED)
    engine.event_queue.schedule(
        "toggle_occupied",
        EventType.SHORTCUT_TOGGLE,
        trigger_time=engine.sim_time + 0.05,
        priority=1,
        target=occupied_edge_id,
    )
    engine.update(0.1)
    assert g.get_edge(occupied_edge_id).status == EdgeStatus.OPEN

    # Schedule a ROAD_BLOCKAGE on a different, unoccupied edge -> SHOULD block it
    other_edge_id = next(eid for eid in g.edges if eid != occupied_edge_id)
    engine.event_queue.schedule(
        "block_empty",
        EventType.ROAD_BLOCKAGE,
        trigger_time=engine.sim_time + 0.05,
        priority=1,
        target=other_edge_id,
        duration=10.0,
    )
    engine.update(0.1)
    assert g.get_edge(other_edge_id).status == EdgeStatus.BLOCKED


def test_track_roads_do_not_cross_or_overlap():
    import math
    from src.data.circuits import build_alpine_circuit, build_cyber_circuit
    from src.ui.renderer import MAIN_CURB_WIDTH

    def _ccw(ax, ay, bx, by, cx, cy):
        return (cy - ay) * (bx - ax) > (by - ay) * (cx - ax)

    def _seg_intersect(a, b, c, d):
        return _ccw(a[0], a[1], c[0], c[1], d[0], d[1]) != _ccw(b[0], b[1], c[0], c[1], d[0], d[1]) and \
               _ccw(a[0], a[1], b[0], b[1], c[0], c[1]) != _ccw(a[0], a[1], b[0], b[1], d[0], d[1])

    def _pt_seg_dist(px, py, x1, y1, x2, y2):
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        if l2 == 0:
            return math.hypot(px - x1, py - y1)
        t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
        return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

    for builder in (build_monza_circuit, build_alpine_circuit, build_cyber_circuit):
        g = builder()
        edges = list(g.edges.values())
        for i in range(len(edges)):
            for j in range(i + 1, len(edges)):
                e1, e2 = edges[i], edges[j]
                if {e1.from_node, e1.to_node} & {e2.from_node, e2.to_node}:
                    continue
                u1, v1 = g.vertices[e1.from_node], g.vertices[e1.to_node]
                u2, v2 = g.vertices[e2.from_node], g.vertices[e2.to_node]
                a, b, c, d = (u1.x, u1.y), (v1.x, v1.y), (u2.x, u2.y), (v2.x, v2.y)
                assert not _seg_intersect(a, b, c, d), f"{g.name}: edges {e1.id} & {e2.id} intersect"
                dist = min(
                    _pt_seg_dist(*a, *c, *d),
                    _pt_seg_dist(*b, *c, *d),
                    _pt_seg_dist(*c, *a, *b),
                    _pt_seg_dist(*d, *a, *b),
                )
                assert dist >= MAIN_CURB_WIDTH, f"{g.name}: edges {e1.id} & {e2.id} too close ({dist:.1f})"


def test_racing_camera_perspective_toggle():
    import os
    import pygame
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    pygame.display.init()
    pygame.font.init()

    from src.ui.renderer import TrackRenderer
    from src.ui.theme import PixelUI
    from src.ui.screens.racing_screen import RacingScreen

    ui = PixelUI()
    renderer = TrackRenderer(ui.font, ui.small_font)
    rs = RacingScreen(build_monza_circuit(), renderer, lambda r: None, lambda: None, ui.font, ui.small_font, ui=ui)
    assert rs.camera_follow is False

    # Press C -> switches to follow-player camera
    rs.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_c))
    assert rs.camera_follow is True
    rs.update(0.1)

    for sw, sh in [(1280, 800), (1920, 1200)]:
        surf = pygame.Surface((sw, sh))
        rs.render(surf)
        assert rs._last_hud_rects is not None
        cam_rect = rs._last_hud_rects[4]
        assert cam_rect.right + 20 <= sw - 18
        assert ui.measure_button_width("CAM: CAR [C]", ui.font, "fullscreen", pad_x=34) <= cam_rect.width
        assert ui.measure_button_width("CAM: MAP [C]", ui.font, "map", pad_x=34) <= cam_rect.width

    # Click HUD button -> switches back to whole-map perspective
    cam_center = rs._last_hud_rects[4].center
    rs.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=cam_center))
    assert rs.camera_follow is False
    rs.render(pygame.Surface((1280, 800)))


def test_racing_countdown_and_finish_banner():
    import os
    import pygame
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    pygame.display.init()
    pygame.font.init()

    from src.ui.renderer import TrackRenderer
    from src.ui.theme import PixelUI
    from src.ui.screens.racing_screen import RacingScreen

    ui = PixelUI()
    renderer = TrackRenderer(ui.font, ui.small_font)
    finished_calls = []
    rs = RacingScreen(build_monza_circuit(), renderer, lambda racers: finished_calls.append(len(racers)), lambda: None, ui.font, ui.small_font, ui=ui)

    assert rs.countdown_timer == 3.0
    surf = pygame.Surface((1280, 800))

    # During 3 -> 2 -> 1 countdown, simulation must stay paused at 0.0s
    rs.update(0.5)   # 2.5 remaining -> shows 3
    assert rs.engine.sim_time == 0.0
    rs.render(surf)
    rs.update(1.0)   # 1.5 remaining -> shows 2
    assert rs.engine.sim_time == 0.0
    rs.render(surf)
    rs.update(1.0)   # 0.5 remaining -> shows 1
    assert rs.engine.sim_time == 0.0
    rs.render(surf)

    # Cross 0 -> race starts
    rs.update(0.75)
    assert rs.countdown_timer == 0.0
    assert rs.engine.sim_time > 0.0

    # Force finish and render FINISH center banner cleanly on both resolutions
    for r in rs.racers:
        r.isFinished = True
    rs.engine.is_race_over = True
    for sw, sh in [(1280, 800), (1920, 1200)]:
        rs.render(pygame.Surface((sw, sh)))


def test_routing_edge_cases_zero_equal_unreachable():
    g = TrackGraph("Routing Edge Cases")
    g.add_vertex(Vertex(id=1, x=0, y=0))
    g.add_vertex(Vertex(id=2, x=0, y=0))
    g.add_vertex(Vertex(id=3, x=10, y=0))
    g.add_vertex(Vertex(id=4, x=10, y=10))
    g.add_vertex(Vertex(id=5, x=50, y=50))  # Disconnected vertex

    # Zero-weight edge 1 -> 2 and equal-cost parallel paths 2->3->4 vs 2->4
    g.add_edge(Edge(id=1, from_node=1, to_node=2, distance=0.0, baseTime=0.0, fuelCost=0.0, difficulty=1))
    g.add_edge(Edge(id=2, from_node=2, to_node=3, distance=5.0, baseTime=5.0, fuelCost=5.0, difficulty=1))
    g.add_edge(Edge(id=3, from_node=3, to_node=4, distance=5.0, baseTime=5.0, fuelCost=5.0, difficulty=1))
    g.add_edge(Edge(id=4, from_node=2, to_node=4, distance=10.0, baseTime=10.0, fuelCost=10.0, difficulty=1))
    weights = CostWeights(w_d=1.0, w_t=0.0, w_f=0.0, w_r=0.0, w_o=0.0)

    # source == target
    for fn in (dijkstra_search, astar_search):
        same = fn(g, 1, 1, weights)
        assert same.found and same.path == [1] and same.final_path_cost == 0.0
        unreach = fn(g, 1, 5, weights)
        assert not unreach.found and unreach.path == []

    # Zero-weight + equal-cost path agreement between Dijkstra and A*
    d_res = dijkstra_search(g, 1, 4, weights)
    a_res = astar_search(g, 1, 4, weights)
    assert d_res.found and a_res.found
    assert abs(d_res.final_path_cost - a_res.final_path_cost) < 1e-6


def test_resource_planning_edge_cases_and_extra_greedy_failures():
    # Insufficient / infeasible refueling plan
    ok_bad, _, _ = refueling_dp(fuel_legs=[60.0, 90.0], tank_capacity=100, initial_fuel=50, max_purchase=40)
    assert not ok_bad

    # Full tank / capacity cap and zero-cost pickup
    items = [
        PickupItem("Z0", cost=0, benefit=15.0),
        PickupItem("Z1", cost=0, benefit=0.0),
        PickupItem("P1", cost=4, benefit=10.0),
    ]
    g_zero = knapsack_greedy(items, budget=4)
    d_zero = knapsack_dp(items, budget=4)
    assert g_zero.max_value == d_zero.max_value == 25.0

    # Two additional Greedy-suboptimal test cases (Section 5.3)
    case2 = [PickupItem("A", 7, 42), PickupItem("B", 5, 25), PickupItem("C", 5, 25)]  # Budget 10: Greedy 42 vs DP 50
    case3 = [PickupItem("X", 8, 40), PickupItem("Y", 6, 27), PickupItem("Z", 6, 27)]  # Budget 12: Greedy 40 vs DP 54
    assert knapsack_greedy(case2, 10).max_value == 42 < knapsack_dp(case2, 10).max_value == 50
    assert knapsack_greedy(case3, 12).max_value == 40 < knapsack_dp(case3, 12).max_value == 54

    # Unavailable station ignored by OpponentController detour
    from src.simulation.opponents import OpponentController
    g = build_monza_circuit()
    for v in g.vertices.values():
        if v.type == VertexType.FUEL_STATION:
            v.active = False
    r = Racer(id=1, name="Test", isHuman=True, strategyType="Balanced", currentVertex=1, fuel=20.0)
    assert OpponentController._plan_with_fuel_detour(g, r, COST_PRESETS["Balanced"], "A*") is None


def test_event_queue_ties_expiration_missing_and_overlapping_effects():
    g = build_monza_circuit()
    eq = EventQueue()

    # Deterministic insertionSequence tie when triggerTime and priority both match
    eq.schedule("first", EventType.NITRO_BOOSTER, trigger_time=5.0, priority=6, target=19)
    eq.schedule("second", EventType.NITRO_BOOSTER, trigger_time=5.0, priority=6, target=20)
    due = eq.pop_due_events(5.0)
    assert [e.eventId for e in due] == ["first", "second"]

    # Missing target ID does not crash and reports route_changed=False
    eq.schedule("bad_edge", EventType.ROAD_BLOCKAGE, trigger_time=6.0, priority=1, target=99999)
    assert eq.process_due_events(6.0, g) is False

    # Overlapping SPEED_RESTRICTION effects on edge 1: expiring one preserves the other
    eq.schedule("slow_1", EventType.SPEED_RESTRICTION, trigger_time=10.0, priority=4, target=1, duration=5.0, payload={"cap_factor": 0.7})
    eq.schedule("slow_2", EventType.SPEED_RESTRICTION, trigger_time=11.0, priority=4, target=1, duration=10.0, payload={"cap_factor": 0.5})
    eq.process_due_events(12.0, g)
    edge1 = g.get_edge(1)
    assert edge1.status == EdgeStatus.RESTRICTED and len(edge1.active_effects) == 2

    # At t=16, slow_1 expires but slow_2 remains active until t=21
    eq.process_due_events(16.0, g)
    assert edge1.status == EdgeStatus.RESTRICTED and "slow_2" in edge1.active_effects
    eq.process_due_events(22.0, g)
    assert edge1.status == EdgeStatus.OPEN and len(edge1.active_effects) == 0


def test_sorting_empty_singleton_and_distributions():
    empty = []
    single = [ChampionshipEntry(racerId=1, racerName="Solo", totalPoints=25)]
    for fn in (merge_sort, quick_sort, heap_sort):
        res_e, _ = fn(empty)
        res_s, _ = fn(single)
        assert res_e == [] and len(res_s) == 1

    # Random / sorted / reverse-sorted / duplicate-heavy agreement + Top-k check
    dataset = [
        ChampionshipEntry(racerId=4, racerName="D", totalPoints=18, wins=0, sumOfFinishPositions=5, bestFastestLap=45.0),
        ChampionshipEntry(racerId=2, racerName="B", totalPoints=25, wins=1, sumOfFinishPositions=3, bestFastestLap=42.0),
        ChampionshipEntry(racerId=1, racerName="A", totalPoints=25, wins=1, sumOfFinishPositions=3, bestFastestLap=42.0),
        ChampionshipEntry(racerId=5, racerName="E", totalPoints=18, wins=0, sumOfFinishPositions=4, bestFastestLap=44.0),
        ChampionshipEntry(racerId=3, racerName="C", totalPoints=25, wins=1, sumOfFinishPositions=2, bestFastestLap=43.0),
    ]
    ordered, _ = merge_sort(dataset)
    for variant in (dataset, ordered, list(reversed(ordered))):
        m, _ = merge_sort(variant)
        q, _ = quick_sort(variant)
        h, _ = heap_sort(variant)
        tk, _ = top_k_heap(variant, k=3)
        assert [x.racerId for x in m] == [x.racerId for x in q] == [x.racerId for x in h] == [3, 1, 2, 5, 4]
        assert [x.racerId for x in tk] == [3, 1, 2]


def test_integration_fuel_dnf_and_invalid_track_rejection():
    # Fuel exhaustion DNF in RaceEngine
    g = build_monza_circuit()
    for v in g.vertices.values():
        if v.type == VertexType.FUEL_STATION:
            v.active = False
    r_low = Racer(id=1, name="Dry", isHuman=True, strategyType="Balanced", currentVertex=1)
    eng = RaceEngine(g, [r_low], total_laps=1)
    eng.states[1].racer.fuel = 1.0
    for _ in range(200):
        eng.update(0.1)
        if r_low.isDNF:
            break
    assert r_low.isDNF and eng.is_race_over

    # TrackValidator rejects an invalid disconnected graph (Challenge 1)
    bad = TrackGraph("Invalid")
    bad.add_vertex(Vertex(id=1, x=0, y=0, type=VertexType.START))
    bad.add_vertex(Vertex(id=2, x=50, y=0, type=VertexType.FINISH))
    valid, errors = TrackValidator.validate(bad)
    assert not valid and len(errors) > 0






