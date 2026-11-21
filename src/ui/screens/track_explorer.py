"""
Screen 2: Track Explorer & Route Planner
Allows interactive path comparison using BFS, DFS, Dijkstra, and A*,
dynamic cost preset evaluation (Balanced, Speed, Economy, Safety),
reachable checkpoints analysis, and dead-end/cycle inspection.
"""

import pygame
from typing import Callable, Dict, Any, List, Optional
from src.core.graph import TrackGraph
from src.core.cost import COST_PRESETS, CostWeights
from src.algorithms.search import bfs_shortest_path, dfs_cycle_detection, dfs_find_dead_ends, bfs_reachable_checkpoints
from src.algorithms.routing import dijkstra_search, astar_search, RoutingStats
from src.ui.renderer import TrackRenderer


class TrackExplorerScreen:
    def __init__(self, 
                 graph: TrackGraph, 
                 renderer: TrackRenderer, 
                 on_back: Callable[[], None],
                 font: pygame.font.Font,
                 small_font: pygame.font.Font):
        self.graph = graph
        self.renderer = renderer
        self.on_back = on_back
        self.font = font
        self.small_font = small_font

        self.start_id: int = 1
        self.goal_id: int = 15
        self.selected_algo: str = "A*"  # "BFS", "DFS", "Dijkstra", "A*"
        self.selected_preset: str = "Balanced"  # "Balanced", "Speed", "Economy", "Safety"

        self.route_stats: Optional[RoutingStats] = None
        self.bfs_path: List[int] = []
        self.highlighted_path: List[int] = []

        self.cycles_info: str = ""
        self.dead_ends_info: str = ""
        self.reachable_cps_info: str = ""

        self.run_analysis()

    def run_analysis(self) -> None:
        """Executes selected routing and search algorithms."""
        weights = COST_PRESETS[self.selected_preset]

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
            # Show cycle and dead end info
            has_cycle, cycles = dfs_cycle_detection(self.graph)
            dead_ends = dfs_find_dead_ends(self.graph, self.goal_id)
            self.cycles_info = f"Cycles: {len(cycles)} detected"
            self.dead_ends_info = f"Dead Ends: {dead_ends}"
            self.highlighted_path = [self.start_id, self.goal_id]

        reachable, unreachable = bfs_reachable_checkpoints(self.graph, self.start_id)
        self.reachable_cps_info = f"Reachable CPs: {len(reachable)} / {len(reachable) + len(unreachable)}"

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
                presets = list(COST_PRESETS.keys())
                curr_i = presets.index(self.selected_preset)
                self.selected_preset = presets[(curr_i + 1) % len(presets)]
                self.run_analysis()

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            # Back button
            if pygame.Rect(30, 20, 100, 36).collidepoint(mx, my):
                self.on_back()
                return

            # Check if clicked on a vertex
            for v in self.graph.vertices.values():
                if (mx - v.x) ** 2 + (my - v.y) ** 2 <= 16 ** 2:
                    if event.button == 1:  # Left click = change goal
                        self.goal_id = v.id
                        self.run_analysis()
                        return

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:  # Right click = change start
            mx, my = event.pos
            for v in self.graph.vertices.values():
                if (mx - v.x) ** 2 + (my - v.y) ** 2 <= 16 ** 2:
                    self.start_id = v.id
                    self.run_analysis()
                    return

    def render(self, surface: pygame.Surface) -> None:
        surface.fill((16, 20, 26))

        # Render Track Graph
        self.renderer.draw_graph(
            surface, self.graph, 
            highlight_path=self.highlighted_path, 
            highlight_color=(0, 240, 255)
        )

        # UI Header & Controls
        back_rect = pygame.Rect(30, 20, 100, 36)
        pygame.draw.rect(surface, (40, 50, 70), back_rect, border_radius=6)
        txt = self.font.render("< BACK", True, (255, 255, 255))
        surface.blit(txt, (back_rect.centerx - txt.get_width() // 2, back_rect.centery - txt.get_height() // 2))

        # Title
        title = self.font.render(f"Track Explorer - {self.graph.name}", True, (255, 255, 255))
        surface.blit(title, (150, 26))

        # Top Control Bar (Algo & Presets)
        ctrl_y = 65
        algo_text = f"Algo [1-4]: {self.selected_algo} | Preset [P]: {self.selected_preset}"
        surface.blit(self.font.render(algo_text, True, (0, 210, 240)), (30, ctrl_y))

        # Stats Panel on Right
        panel = pygame.Rect(surface.get_width() - 320, 20, 300, 260)
        pygame.draw.rect(surface, (22, 28, 38), panel, border_radius=8)
        pygame.draw.rect(surface, (45, 60, 85), panel, width=2, border_radius=8)

        py = 35
        surface.blit(self.font.render(f"Start Node: {self.start_id} (R-Click)", True, (100, 230, 150)), (panel.x + 15, py))
        py += 26
        surface.blit(self.font.render(f"Goal Node: {self.goal_id} (L-Click)", True, (240, 180, 80)), (panel.x + 15, py))
        py += 30

        if self.route_stats and self.route_stats.found:
            surface.blit(self.small_font.render(f"Optimal Cost: {self.route_stats.final_path_cost:.3f}", True, (255, 255, 255)), (panel.x + 15, py))
            py += 22
            surface.blit(self.small_font.render(f"Distance: {self.route_stats.total_distance:.1f} m", True, (200, 210, 220)), (panel.x + 15, py))
            py += 22
            surface.blit(self.small_font.render(f"Travel Time: {self.route_stats.total_time:.2f} s", True, (200, 210, 220)), (panel.x + 15, py))
            py += 22
            surface.blit(self.small_font.render(f"Fuel Consumption: {self.route_stats.total_fuel:.1f} u", True, (200, 210, 220)), (panel.x + 15, py))
            py += 22
            surface.blit(self.small_font.render(f"Vertices Expanded: {self.route_stats.expanded_vertices}", True, (150, 190, 255)), (panel.x + 15, py))
            py += 22
            surface.blit(self.small_font.render(f"Heap Operations: {self.route_stats.heap_operations}", True, (150, 190, 255)), (panel.x + 15, py))
        elif self.highlighted_path:
            surface.blit(self.small_font.render(f"Path Hops: {len(self.highlighted_path) - 1} edges", True, (255, 255, 255)), (panel.x + 15, py))
            py += 24
            path_str = " -> ".join(map(str, self.highlighted_path[:8]))
            if len(self.highlighted_path) > 8:
                path_str += "..."
            surface.blit(self.small_font.render(f"Path: {path_str}", True, (180, 200, 220)), (panel.x + 15, py))

        # Bottom Instructions
        hint = self.small_font.render(f"{self.reachable_cps_info} | {self.cycles_info} | {self.dead_ends_info}", True, (140, 160, 180))
        surface.blit(hint, (30, surface.get_height() - 30))
