"""
Screen 2: Track Explorer & Route Planner
Pixel-UI redesigned explorer comparing BFS, DFS, Dijkstra, and A* with
dynamic button layout and uniform PixelSeries typography (zero clipping).
"""

import pygame
from typing import Callable, List, Optional, Tuple
from src.core.graph import TrackGraph
from src.core.cost import COST_PRESETS
from src.algorithms.search import (
    bfs_shortest_path,
    dfs_cycle_detection,
    dfs_find_dead_ends,
    bfs_reachable_checkpoints,
    dfs_bounded_simple_paths,
)
from src.algorithms.routing import (
    dijkstra_search,
    astar_search,
    plan_checkpoint_route,
    RoutingStats,
)
from src.algorithms.resource_planning import PickupItem, knapsack_dp, refueling_dp
from src.core.models import VertexType
from src.ui.renderer import TrackRenderer
from src.ui.theme import PixelUI


class TrackExplorerScreen:
    def __init__(self,
                 graph: TrackGraph,
                 renderer: TrackRenderer,
                 on_back: Callable[[], None],
                 font,
                 small_font,
                 circuits: Optional[List[TrackGraph]] = None,
                 ui: Optional[PixelUI] = None):
        self.circuits = circuits if circuits else [graph]
        self.circuit_idx = 0
        for i, c in enumerate(self.circuits):
            if c.name == graph.name:
                self.circuit_idx = i
                break
        self.graph = self.circuits[self.circuit_idx]
        self.renderer = renderer
        self.on_back = on_back
        self.ui = ui if ui is not None else PixelUI()
        self.font = self.ui.font if font is None else font
        self.small_font = self.ui.small_font if small_font is None else small_font

        self.start_id: int = 1
        self.goal_id: int = 15
        self.selected_algo: str = "A*"
        self.selected_preset: str = "Balanced"
        self.route_mode: str = "Circuit"

        self.route_stats: Optional[RoutingStats] = None
        self.highlighted_path: List[int] = []
        self.dfs_paths: List[List[int]] = []
        self.dfs_path_idx: int = 0

        self.cycles_info: str = ""
        self.dead_ends_info: str = ""
        self.reachable_cps_info: str = ""
        self.resource_info: str = ""

        self.run_analysis()

    def _sequential_search_path(self, mode: str) -> List[int]:
        checkpoints = self.graph.get_checkpoints_in_order()
        finish_v = self.graph.get_finish_vertex()
        targets = [cp.id for cp in checkpoints]
        if finish_v and (not targets or targets[-1] != finish_v.id):
            targets.append(finish_v.id)

        full_path: List[int] = [self.start_id]
        curr = self.start_id
        for target in targets:
            if curr == target:
                continue
            if mode == "BFS":
                leg = bfs_shortest_path(self.graph, curr, target)
                leg_path = leg.path if leg.found else []
            else:
                paths = dfs_bounded_simple_paths(self.graph, curr, target, max_paths=1, max_depth=25)
                leg_path = paths[0] if paths else []

            if not leg_path:
                return full_path
            full_path.extend(leg_path[1:])
            curr = target
        return full_path

    def run_analysis(self) -> None:
        weights = COST_PRESETS[self.selected_preset]
        _, cycles = dfs_cycle_detection(self.graph)
        finish_v = self.graph.get_finish_vertex()
        dead_ends = dfs_find_dead_ends(self.graph, finish_v.id if finish_v else self.goal_id)
        self.cycles_info = f"Cycles: {len(cycles)} detected"
        self.dead_ends_info = f"Dead Ends: {dead_ends}"
        reachable, unreachable = bfs_reachable_checkpoints(self.graph, self.start_id)
        self.reachable_cps_info = f"Reachable CPs: {len(reachable)} / {len(reachable) + len(unreachable)}"

        self.dfs_paths = []
        if self.route_mode == "Circuit":
            if self.selected_algo == "BFS":
                self.highlighted_path = self._sequential_search_path("BFS")
                self.route_stats = None
            elif self.selected_algo == "DFS":
                self.highlighted_path = self._sequential_search_path("DFS")
                self.route_stats = None
            elif self.selected_algo in ("Dijkstra", "A*"):
                res = plan_checkpoint_route(
                    self.graph, self.start_id, 1, weights, algorithm=self.selected_algo
                )
                self.route_stats = res
                self.highlighted_path = res.path
        else:
            if self.selected_algo == "BFS":
                res = bfs_shortest_path(self.graph, self.start_id, self.goal_id)
                self.highlighted_path = res.path
                self.route_stats = None
            elif self.selected_algo == "Dijkstra":
                res = dijkstra_search(self.graph, self.start_id, self.goal_id, weights)
                self.route_stats = res
                self.highlighted_path = res.path
            elif self.selected_algo == "A*":
                res = astar_search(self.graph, self.start_id, self.goal_id, weights)
                self.route_stats = res
                self.highlighted_path = res.path
            elif self.selected_algo == "DFS":
                self.dfs_paths = dfs_bounded_simple_paths(
                    self.graph, self.start_id, self.goal_id, max_paths=5, max_depth=25
                )
                self.dfs_path_idx = min(self.dfs_path_idx, max(0, len(self.dfs_paths) - 1))
                self.highlighted_path = self.dfs_paths[self.dfs_path_idx] if self.dfs_paths else []
                self.route_stats = None

        # Act 3 resource planner summary using exact Refueling DP & Knapsack DP
        if self.route_stats and self.route_stats.found:
            feasible, _, _ = refueling_dp(
                fuel_legs=[self.route_stats.total_fuel],
                tank_capacity=100,
                initial_fuel=100,
                max_purchase=40,
            )
            nitro_items = [
                PickupItem(id=f"N{v.id}", cost=max(1, i * 4), benefit=24.0 + i * 6.0)
                for i, v in enumerate(
                    sorted((vx for vx in self.graph.vertices.values() if vx.type == VertexType.NITRO_PICKUP), key=lambda x: x.id),
                    start=1,
                )
            ]
            dp_pick = knapsack_dp(nitro_items, budget=10, store_table=False) if nitro_items else None
            pick_ids = [it.id for it in dp_pick.selected_items] if dp_pick else []
            self.resource_info = f"Fuel Plan: {'OK' if feasible else 'Pit Needed'} | DP Pickups: {pick_ids}"
        else:
            self.resource_info = ""

    def _toolbar_rects(self) -> Tuple[pygame.Rect, pygame.Rect, pygame.Rect, pygame.Rect, List[Tuple[str, pygame.Rect]]]:
        x = 18
        y1, h1 = 16, 44
        back_w = self.ui.measure_button_width("BACK", self.font, "arrow_left", min_width=114)
        back_rect = pygame.Rect(x, y1, back_w, h1)
        x += back_w + 10

        circ_lbl = f"{self.graph.name} [C]"
        circ_w = self.ui.measure_button_width(circ_lbl, self.font, "refresh", min_width=210)
        circuit_rect = pygame.Rect(x, y1, circ_w, h1)
        x += circ_w + 10

        mode_lbl = f"{self.route_mode} [M]"
        mode_w = self.ui.measure_button_width(mode_lbl, self.font, "cycle", min_width=170)
        mode_rect = pygame.Rect(x, y1, mode_w, h1)
        x += mode_w + 10

        pres_lbl = f"{self.selected_preset} [P]"
        pres_w = self.ui.measure_button_width(pres_lbl, self.font, "star", min_width=160)
        preset_rect = pygame.Rect(x, y1, pres_w, h1)

        # Row 2: Algorithm Tabs dynamically sized to text
        ax = 18
        y2, h2 = 68, 40
        algo_rects = []
        for idx, algo_name in enumerate(["BFS", "DFS", "Dijkstra", "A*"], start=1):
            aw = self.ui.measure_button_width(f"{algo_name} [{idx}]", self.font, None, min_width=112, pad_x=34)
            algo_rects.append((algo_name, pygame.Rect(ax, y2, aw, h2)))
            ax += aw + 10

        return back_rect, circuit_rect, mode_rect, preset_rect, algo_rects

    def _cycle_preset(self) -> None:
        presets = list(COST_PRESETS.keys())
        self.selected_preset = presets[(presets.index(self.selected_preset) + 1) % len(presets)]
        self.run_analysis()

    def _cycle_circuit(self) -> None:
        if len(self.circuits) > 1:
            self.circuit_idx = (self.circuit_idx + 1) % len(self.circuits)
            self.graph = self.circuits[self.circuit_idx]
            start_v = self.graph.get_start_vertex()
            finish_v = self.graph.get_finish_vertex()
            self.start_id = start_v.id if start_v else 1
            self.goal_id = finish_v.id if finish_v else 15
            self.run_analysis()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.on_back()
            elif event.key == pygame.K_1:
                self.selected_algo = "BFS"
                self.run_analysis()
            elif event.key == pygame.K_2:
                self.selected_algo = "DFS"
                self.run_analysis()
            elif event.key == pygame.K_3:
                self.selected_algo = "Dijkstra"
                self.run_analysis()
            elif event.key == pygame.K_4:
                self.selected_algo = "A*"
                self.run_analysis()
            elif event.key == pygame.K_p:
                self._cycle_preset()
            elif event.key == pygame.K_m:
                self.route_mode = "Point-to-Point" if self.route_mode == "Circuit" else "Circuit"
                self.run_analysis()
            elif event.key == pygame.K_a and self.selected_algo == "DFS" and self.dfs_paths:
                self.dfs_path_idx = (self.dfs_path_idx + 1) % len(self.dfs_paths)
                self.highlighted_path = self.dfs_paths[self.dfs_path_idx]
            elif event.key == pygame.K_c:
                self._cycle_circuit()

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            back_rect, circuit_rect, mode_rect, preset_rect, algo_rects = self._toolbar_rects()
            if back_rect.collidepoint(mx, my):
                self.on_back()
                return
            if circuit_rect.collidepoint(mx, my):
                self._cycle_circuit()
                return
            if mode_rect.collidepoint(mx, my):
                self.route_mode = "Point-to-Point" if self.route_mode == "Circuit" else "Circuit"
                self.run_analysis()
                return
            if preset_rect.collidepoint(mx, my):
                self._cycle_preset()
                return
            for algo_name, arect in algo_rects:
                if arect.collidepoint(mx, my):
                    self.selected_algo = algo_name
                    self.run_analysis()
                    return

            surf = pygame.display.get_surface()
            sw, sh = surf.get_size() if surf else (1200, 800)
            wx, wy = self.renderer.screen_to_world(mx, my, sw, sh)
            for v in self.graph.vertices.values():
                if (wx - v.x) ** 2 + (wy - v.y) ** 2 <= 22 ** 2:
                    self.goal_id = v.id
                    self.route_mode = "Point-to-Point"
                    self.dfs_path_idx = 0
                    self.run_analysis()
                    return

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            mx, my = event.pos
            surf = pygame.display.get_surface()
            sw, sh = surf.get_size() if surf else (1200, 800)
            wx, wy = self.renderer.screen_to_world(mx, my, sw, sh)
            for v in self.graph.vertices.values():
                if (wx - v.x) ** 2 + (wy - v.y) ** 2 <= 22 ** 2:
                    self.start_id = v.id
                    self.route_mode = "Point-to-Point"
                    self.dfs_path_idx = 0
                    self.run_analysis()
                    return

    def render(self, surface: pygame.Surface) -> None:
        surface.fill((16, 20, 26))
        sw, sh = surface.get_size()
        mx, my = pygame.mouse.get_pos()

        self.renderer.draw_graph(
            surface, self.graph,
            highlight_path=self.highlighted_path,
            highlight_color=(0, 240, 255)
        )

        # Top Pixel Toolbar
        back_rect, circuit_rect, mode_rect, preset_rect, algo_rects = self._toolbar_rects()
        self.ui.draw_button(surface, back_rect, "BACK", self.font, theme="crimson",
                            state="hover" if back_rect.collidepoint(mx, my) else "normal", icon="arrow_left")
        self.ui.draw_button(surface, circuit_rect, f"{self.graph.name} [C]", self.font, theme="stone",
                            state="hover" if circuit_rect.collidepoint(mx, my) else "normal", icon="refresh")
        self.ui.draw_button(surface, mode_rect, f"{self.route_mode} [M]", self.font, theme="dark",
                            state="hover" if mode_rect.collidepoint(mx, my) else "normal", icon="cycle")
        self.ui.draw_button(surface, preset_rect, f"{self.selected_preset} [P]", self.font, theme="gold",
                            state="hover" if preset_rect.collidepoint(mx, my) else "normal", icon="star")

        for idx, (algo_name, arect) in enumerate(algo_rects, start=1):
            active = self.selected_algo == algo_name
            theme = "gold" if active else "stone"
            state = "pressed" if active else ("hover" if arect.collidepoint(mx, my) else "normal")
            self.ui.draw_button(surface, arect, f"{algo_name} [{idx}]", self.font, theme=theme, state=state)

        # Right-Side Route Analysis Panel dynamically sized so no line ever clips
        hdr_text = f"ROUTE PLANNER ({self.selected_algo})"
        sub_text = f"Start: {self.start_id} (R-Click) | Goal: {self.goal_id} (L-Click)"
        rows: List[Tuple[str, Tuple[int, int, int]]] = []
        if self.route_stats and self.route_stats.found:
            rows = [
                (f"Optimal Cost: {self.route_stats.final_path_cost:.3f}", (255, 255, 255)),
                (f"Distance: {self.route_stats.total_distance:.1f} m", (215, 225, 235)),
                (f"Travel Time: {self.route_stats.total_time:.2f} s", (215, 225, 235)),
                (f"Fuel Est.: {self.route_stats.total_fuel:.1f} units", (215, 225, 235)),
                (f"Expanded Vertices: {self.route_stats.expanded_vertices}", (181, 236, 245)),
                (f"Heap Operations: {self.route_stats.heap_operations}", (181, 236, 245)),
                (f"Path Hops: {max(0, len(self.highlighted_path) - 1)} edges", (143, 209, 100)),
            ]
            if self.resource_info:
                rows.append((self.resource_info, (247, 214, 90)))
        elif self.highlighted_path:
            rows.append((f"Path Hops: {len(self.highlighted_path) - 1} edges", (255, 255, 255)))
            if self.dfs_paths:
                rows.append((f"DFS Alt Path {self.dfs_path_idx + 1}/{len(self.dfs_paths)} ([A] Next)", (247, 214, 90)))
            path_str = " -> ".join(map(str, self.highlighted_path[:6]))
            if len(self.highlighted_path) > 6:
                path_str += " -> ..."
            rows.append((f"Path: {path_str}", (200, 220, 240)))
        else:
            rows.append(("Target unreachable from Start!", (240, 110, 110)))

        max_text_w = max(
            self.font.size(hdr_text)[0] + 32,
            self.font.size(sub_text)[0],
            *(self.font.size(t)[0] for t, _ in rows)
        )
        panel_w = max(360, max_text_w + 36)
        panel_h = 98 + len(rows) * 28 + 16
        panel = pygame.Rect(sw - panel_w - 18, 16, panel_w, panel_h)
        self.ui.draw_panel(surface, panel, theme="dark")

        py = panel.y + 18
        chart_icon = self.ui.get_icon("chart", 20)
        if chart_icon:
            surface.blit(chart_icon, (panel.x + 16, py + 1))
        surface.blit(self.font.render(hdr_text, False, (247, 214, 90)), (panel.x + 44, py))
        py += 32
        surface.blit(self.font.render(sub_text, False, (180, 225, 195)), (panel.x + 16, py))
        py += 30
        for text, col in rows:
            surface.blit(self.font.render(text, False, col), (panel.x + 16, py))
            py += 28

        # Bottom Graph Diagnostics Bar
        hint = self.font.render(f"{self.reachable_cps_info}  |  {self.cycles_info}  |  {self.dead_ends_info}", False, (223, 226, 232))
        hint_bg = pygame.Rect(18, sh - 52, hint.get_width() + 36, 38)
        self.ui.draw_panel(surface, hint_bg, theme="dark")
        surface.blit(hint, (hint_bg.x + 18, hint_bg.centery - hint.get_height() // 2))
