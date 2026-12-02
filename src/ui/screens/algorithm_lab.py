"""
Screen 4: Algorithm Lab & Visualizer
Provides interactive step-through and real-time visualization of the EXACT same algorithms
used in gameplay: BFS, DFS, Dijkstra, A*, Knapsack DP, and Sorting.
Displays real-time operation counters (expanded vertices, relaxed edges, heap ops, comparisons).
"""

import pygame
from typing import Callable, List, Optional, Tuple, Set, Dict, Any
from src.core.graph import TrackGraph
from src.core.cost import COST_PRESETS, calculate_edge_cost, get_min_cost_per_distance
from src.algorithms.resource_planning import PickupItem, knapsack_dp
from src.algorithms.sorting import merge_sort, quick_sort, heap_sort, ChampionshipEntry
from src.ui.renderer import TrackRenderer
from src.ui.theme import PixelUI


class AlgorithmLabScreen:
    def __init__(self,
                 graph: TrackGraph,
                 renderer: TrackRenderer,
                 on_back: Callable[[], None],
                 font,
                 small_font,
                 ui: Optional[PixelUI] = None):
        self.graph = graph
        self.renderer = renderer
        self.on_back = on_back
        self.ui = ui if ui is not None else PixelUI()
        self.font = self.ui.font if font is None else font
        self.small_font = self.ui.small_font if small_font is None else small_font

        self.algos = ["Dijkstra", "A*", "BFS", "DFS", "Knapsack DP", "Sorting"]
        self.current_algo_idx = 0

        # Step-through state
        self.step_index = 0
        self.steps: List[Dict[str, Any]] = []
        self.is_auto_playing: bool = False
        self.auto_timer: float = 0.0

        self.start_node = 1
        self.goal_node = 15

        self.prepare_algorithm_steps()

    def prepare_algorithm_steps(self) -> None:
        """Builds step sequence calling the identical gameplay algorithmic logic."""
        self.steps = []
        self.step_index = 0
        algo_name = self.algos[self.current_algo_idx]

        if algo_name in ("Dijkstra", "A*"):
            is_astar = (algo_name == "A*")
            weights = COST_PRESETS["Balanced"]
            min_ratio = get_min_cost_per_distance(list(self.graph.edges.values()), weights)

            dist = {self.start_node: 0.0}
            visited: Set[int] = set()
            parent = {}
            expanded_count = 0
            relaxed_count = 0

            from src.core.min_heap import BinaryMinHeap
            heap = BinaryMinHeap[Tuple[float, float, int]](key=lambda x: (x[0], x[1]))
            h0 = self.graph.euclidean_distance(self.start_node, self.goal_node) * min_ratio if is_astar else 0.0
            heap.insert((h0, 0.0, self.start_node))

            self.steps.append({
                "u": self.start_node,
                "visited": set(),
                "path": [self.start_node],
                "expanded": 0,
                "relaxed": 0,
                "msg": f"Initialized {algo_name} at start node {self.start_node}"
            })

            while not heap.is_empty():
                f_cost, g_cost, u = heap.extract_min()
                if u in visited:
                    continue
                visited.add(u)
                expanded_count += 1

                # Reconstruct partial path to u
                curr = u
                path_to_u = []
                while curr in parent:
                    path_to_u.append(curr)
                    curr = parent[curr]
                path_to_u.append(self.start_node)
                path_to_u.reverse()

                self.steps.append({
                    "u": u,
                    "visited": set(visited),
                    "path": path_to_u,
                    "expanded": expanded_count,
                    "relaxed": relaxed_count,
                    "msg": f"Expanded vertex {u} (Cost: {g_cost:.2f})"
                })

                if u == self.goal_node:
                    self.steps.append({
                        "u": u,
                        "visited": set(visited),
                        "path": path_to_u,
                        "expanded": expanded_count,
                        "relaxed": relaxed_count,
                        "msg": f"Goal vertex {self.goal_node} reached! Optimal path found."
                    })
                    break

                for v, edge in self.graph.get_outgoing_edges(u, include_blocked=False):
                    relaxed_count += 1
                    c = calculate_edge_cost(edge, weights)
                    tentative = g_cost + c
                    if tentative < dist.get(v, float('inf')):
                        dist[v] = tentative
                        parent[v] = u
                        h = self.graph.euclidean_distance(v, self.goal_node) * min_ratio if is_astar else 0.0
                        heap.insert((tentative + h, tentative, v))

        elif algo_name == "BFS":
            from collections import deque
            queue = deque([self.start_node])
            visited = {self.start_node}
            parent = {}
            visited_count = 0
            examined_count = 0

            self.steps.append({
                "u": self.start_node,
                "visited": set(visited),
                "path": [self.start_node],
                "expanded": 0,
                "relaxed": 0,
                "msg": f"BFS initialized at start node {self.start_node}"
            })

            while queue:
                u = queue.popleft()
                visited_count += 1

                curr = u
                path_to_u = []
                while curr in parent:
                    path_to_u.append(curr)
                    curr = parent[curr]
                path_to_u.append(self.start_node)
                path_to_u.reverse()

                self.steps.append({
                    "u": u,
                    "visited": set(visited),
                    "path": path_to_u,
                    "expanded": visited_count,
                    "relaxed": examined_count,
                    "msg": f"BFS visited vertex {u}"
                })

                if u == self.goal_node:
                    break

                for v, _ in self.graph.get_outgoing_edges(u, include_blocked=False):
                    examined_count += 1
                    if v not in visited:
                        visited.add(v)
                        parent[v] = u
                        queue.append(v)

        elif algo_name == "DFS":
            visited: Set[int] = set()
            on_stack: Set[int] = set()
            parent: Dict[int, int] = {}
            visited_count = 0
            examined_count = 0
            cycles_found = 0

            self.steps.append({
                "u": self.start_node,
                "visited": set(),
                "path": [self.start_node],
                "expanded": 0,
                "relaxed": 0,
                "msg": f"DFS initialized at start node {self.start_node}"
            })

            def _dfs_trace(u: int) -> None:
                nonlocal visited_count, examined_count, cycles_found
                visited.add(u)
                on_stack.add(u)
                visited_count += 1

                curr = u
                path_to_u = []
                while curr in parent:
                    path_to_u.append(curr)
                    curr = parent[curr]
                path_to_u.append(self.start_node)
                path_to_u.reverse()

                self.steps.append({
                    "u": u,
                    "visited": set(visited),
                    "path": path_to_u,
                    "expanded": visited_count,
                    "relaxed": examined_count,
                    "msg": f"DFS discovered vertex {u} (depth {len(path_to_u) - 1})"
                })

                for v, edge in self.graph.get_outgoing_edges(u, include_blocked=False):
                    examined_count += 1
                    if not edge.directed and parent.get(u) == v:
                        continue
                    if v in on_stack:
                        cycles_found += 1
                        self.steps.append({
                            "u": u,
                            "visited": set(visited),
                            "path": path_to_u + [v],
                            "expanded": visited_count,
                            "relaxed": examined_count,
                            "msg": f"DFS detected back-edge cycle {u} -> {v} (cycles: {cycles_found})"
                        })
                    elif v not in visited:
                        parent[v] = u
                        _dfs_trace(v)

                on_stack.remove(u)

            _dfs_trace(self.start_node)

        elif algo_name == "Knapsack DP":
            # Demonstration of Section 5.3 0/1 knapsack table build
            items = [
                PickupItem("A", cost=6, benefit=30, name="Detour Nitro A"),
                PickupItem("B", cost=5, benefit=24, name="Station Boost B"),
                PickupItem("C", cost=5, benefit=24, name="Shortcut Charge C"),
            ]
            res = knapsack_dp(items, budget=10, store_table=True)
            self.steps.append({
                "u": self.start_node,
                "visited": set(),
                "path": [],
                "expanded": res.states_computed,
                "relaxed": len(items),
                "msg": f"Knapsack DP: Optimal Value = {res.max_value} (Selected: {[i.id for i in res.selected_items]})"
            })

        elif algo_name == "Sorting":
            entries = [
                ChampionshipEntry(racerId=3, racerName="Rival Beta", totalPoints=25, wins=1),
                ChampionshipEntry(racerId=1, racerName="Player 1", totalPoints=25, wins=1),
                ChampionshipEntry(racerId=2, racerName="Rival Alpha", totalPoints=18, wins=0),
                ChampionshipEntry(racerId=4, racerName="Rival Gamma", totalPoints=15, wins=0),
            ]
            sorted_entries, stats = merge_sort(entries)
            self.steps.append({
                "u": self.start_node,
                "visited": set(),
                "path": [],
                "expanded": stats.comparisons,
                "relaxed": len(entries),
                "msg": f"Merge Sort complete: {stats.comparisons} comparisons. Ranked: {[e.racerName for e in sorted_entries]}"
            })

    def _toolbar_rects(self):
        x = 18
        y, h = 16, 44
        specs = [
            ("BACK", "arrow_left", 112),
            (f"{self.algos[self.current_algo_idx]} [TAB]", "swap", 210),
            ("PREV", "arrow_left", 114),
            ("NEXT [N]", "fast_forward", 130),
            ("PAUSE" if self.is_auto_playing else "PLAY", "pause" if self.is_auto_playing else "play", 120),
            ("RESET", "undo", 120),
        ]
        rects = []
        for lbl, icon, min_w in specs:
            w = self.ui.measure_button_width(lbl, self.font, icon, min_width=min_w, pad_x=34)
            rects.append(pygame.Rect(x, y, w, h))
            x += w + 10
        return tuple(rects)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.on_back()
            elif event.key == pygame.K_TAB:
                self.current_algo_idx = (self.current_algo_idx + 1) % len(self.algos)
                self.prepare_algorithm_steps()
            elif event.key == pygame.K_RIGHT or event.key == pygame.K_n:
                if self.step_index < len(self.steps) - 1:
                    self.step_index += 1
            elif event.key == pygame.K_LEFT or event.key == pygame.K_p:
                if self.step_index > 0:
                    self.step_index -= 1
            elif event.key == pygame.K_SPACE:
                self.is_auto_playing = not self.is_auto_playing
            elif event.key == pygame.K_r:
                self.step_index = 0
                self.is_auto_playing = False

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            back_r, algo_r, prev_r, next_r, play_r, reset_r = self._toolbar_rects()
            if back_r.collidepoint(mx, my):
                self.on_back()
            elif algo_r.collidepoint(mx, my):
                self.current_algo_idx = (self.current_algo_idx + 1) % len(self.algos)
                self.prepare_algorithm_steps()
            elif prev_r.collidepoint(mx, my):
                if self.step_index > 0:
                    self.step_index -= 1
            elif next_r.collidepoint(mx, my):
                if self.step_index < len(self.steps) - 1:
                    self.step_index += 1
            elif play_r.collidepoint(mx, my):
                self.is_auto_playing = not self.is_auto_playing
            elif reset_r.collidepoint(mx, my):
                self.step_index = 0
                self.is_auto_playing = False

    def update(self, dt: float) -> None:
        if self.is_auto_playing:
            self.auto_timer += dt
            if self.auto_timer >= 0.35:
                self.auto_timer = 0.0
                if self.step_index < len(self.steps) - 1:
                    self.step_index += 1
                else:
                    self.is_auto_playing = False

    def render(self, surface: pygame.Surface) -> None:
        surface.fill((16, 20, 26))
        sw, sh = surface.get_size()
        mx, my = pygame.mouse.get_pos()

        curr_step = self.steps[self.step_index] if self.steps else {}
        highlight_path = curr_step.get("path", [])

        self.renderer.draw_graph(
            surface, self.graph,
            highlight_path=highlight_path,
            highlight_color=(0, 255, 180)
        )

        # Highlight all visited vertices
        for v_id in curr_step.get("visited", set()):
            v = self.graph.vertices.get(v_id)
            if v:
                sx, sy = self.renderer.world_to_screen(v.x, v.y, sw, sh)
                pygame.draw.circle(surface, (0, 220, 255), (int(sx), int(sy)), 18, 3)

        # Top Pixel Toolbar
        back_r, algo_r, prev_r, next_r, play_r, reset_r = self._toolbar_rects()
        self.ui.draw_button(surface, back_r, "BACK", self.font, theme="crimson",
                            state="hover" if back_r.collidepoint(mx, my) else "normal", icon="arrow_left")
        self.ui.draw_button(surface, algo_r, f"{self.algos[self.current_algo_idx]} [TAB]", self.font, theme="dark",
                            state="hover" if algo_r.collidepoint(mx, my) else "normal", icon="swap")
        self.ui.draw_button(surface, prev_r, "PREV", self.font, theme="stone",
                            state="hover" if prev_r.collidepoint(mx, my) else "normal", icon="arrow_left")
        self.ui.draw_button(surface, next_r, "NEXT [N]", self.font, theme="stone",
                            state="hover" if next_r.collidepoint(mx, my) else "normal", icon="fast_forward")
        self.ui.draw_button(
            surface, play_r,
            "PAUSE" if self.is_auto_playing else "PLAY",
            self.font,
            theme="gold" if self.is_auto_playing else "wood",
            state="hover" if play_r.collidepoint(mx, my) else "normal",
            icon="pause" if self.is_auto_playing else "play"
        )
        self.ui.draw_button(surface, reset_r, "RESET", self.font, theme="stone",
                            state="hover" if reset_r.collidepoint(mx, my) else "normal", icon="undo")

        # Bottom Inspector Panel
        info_panel = pygame.Rect(18, sh - 110, sw - 36, 92)
        self.ui.draw_panel(surface, info_panel, theme="dark")

        step_info = f"Step {self.step_index + 1} / {len(self.steps)}   |   Expanded / Visited: {curr_step.get('expanded', 0)}   |   Relaxed / Examined: {curr_step.get('relaxed', 0)}"
        surface.blit(self.font.render(step_info, False, (247, 214, 90)), (info_panel.x + 20, info_panel.y + 18))

        msg = curr_step.get("msg", "")
        surface.blit(self.font.render(msg, False, (235, 240, 248)), (info_panel.x + 20, info_panel.y + 50))
