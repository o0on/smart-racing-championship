"""
Screen 3: Racing Screen
Top-down live 2D racing with pixel-art car sprites, themed 4-lane tracks,
and uniform PixelSeries HUD widgets (Main_UI fuel gauge, Fuel_bar,
Speed_indicator_numbers, Race_progress, Player_arrow_indicator, GameUIKit panels/buttons).
"""

import math
from typing import Callable, List, Optional
import pygame
from src.core.graph import TrackGraph
from src.core.models import Racer, EventType
from src.core.event_queue import EventQueue
from src.simulation.race_engine import RaceEngine
from src.ui.renderer import TrackRenderer, RACER_COLORS, LANE_OFFSETS
from src.ui.theme import PixelUI


class RacingScreen:
    def __init__(self,
                 graph: TrackGraph,
                 renderer: TrackRenderer,
                 on_race_finished: Callable[[List[Racer]], None],
                 on_exit: Callable[[], None],
                 font,
                 small_font,
                 total_laps: int = 2,
                 ui: Optional[PixelUI] = None):
        self.graph = graph
        self.renderer = renderer
        self.on_race_finished = on_race_finished
        self.on_exit = on_exit
        self.ui = ui if ui is not None else PixelUI()
        self.font = self.ui.font if font is None else font
        self.small_font = self.ui.small_font if small_font is None else small_font

        self.human_presets = ["Balanced", "Speed", "Economy", "Safety"]
        self.human_preset_idx = 0
        self.racers = [
            Racer(id=1, name="Player 1 (Human)", isHuman=True, strategyType=self.human_presets[0], currentVertex=1),
            Racer(id=2, name="Rival Alpha (Main)", isHuman=False, strategyType="fixed_main", currentVertex=1),
            Racer(id=3, name="Rival Beta (Shortcut)", isHuman=False, strategyType="shortcut_seeker", currentVertex=1),
            Racer(id=4, name="Rival Gamma (Dist)", isHuman=False, strategyType="shortest_distance", currentVertex=1),
        ]

        self.event_queue = EventQueue()
        self.event_queue.schedule("block_1", EventType.ROAD_BLOCKAGE, trigger_time=8.0, priority=1, target=5, duration=15.0)
        self.event_queue.schedule("oil_1", EventType.OIL_SPILL, trigger_time=14.0, priority=3, target=8, duration=18.0)
        self.event_queue.schedule("sc_toggle", EventType.SHORTCUT_TOGGLE, trigger_time=20.0, priority=2, target=27)

        self.engine = RaceEngine(
            graph=self.graph,
            racers=self.racers,
            total_laps=total_laps,
            event_queue=self.event_queue
        )
        self.last_pos = {r.id: self.engine.get_racer_position(r.id) for r in self.racers}
        self.headings = {}
        self.lane_vectors = {}
        for idx, r in enumerate(self.racers):
            state = self.engine.states[r.id]
            if len(state.planned_path) >= 2:
                u = self.graph.vertices[state.planned_path[0]]
                v = self.graph.vertices[state.planned_path[1]]
                angle = math.atan2(v.y - u.y, v.x - u.x)
            else:
                angle = 0.0
            self.headings[r.id] = angle
            lane_off = LANE_OFFSETS[idx % len(LANE_OFFSETS)]
            self.lane_vectors[r.id] = (-math.sin(angle) * lane_off, math.cos(angle) * lane_off)

        self.countdown_timer: float = 3.0
        self.notification: str = ""
        self.notification_timer: float = 0.0
        self.camera_follow: bool = False
        self.cam_pos = self.engine.get_racer_position(1)
        self._world_surf: Optional[pygame.Surface] = None
        self._last_hud_rects = None

    def _compute_hud_layout(self, sw: int, sh: int):
        p1 = self.racers[0]
        exit_w = self.ui.measure_button_width("EXIT", self.font, "close", min_width=112, pad_x=36)
        exit_rect = pygame.Rect(18, 16, exit_w, 44)

        gauge_scale = 2 if sh >= 950 else 1
        panel_h = max(130, 80 * gauge_scale + 24)
        panel_y = sh - panel_h - 14

        gauge_w = 32 * gauge_scale
        info_x = 18 + 16 + gauge_w + 16

        strat_lbl = f"{p1.strategyType} [P]"
        pit_lbl = "PIT [F]"
        nitro_lbl = "NITRO"
        strat_w = self.ui.measure_button_width(strat_lbl, self.font, "cycle", min_width=180, pad_x=34)
        pit_w = self.ui.measure_button_width(pit_lbl, self.font, "undo", min_width=120, pad_x=34)
        nitro_w = self.ui.measure_button_width(nitro_lbl, self.font, "lightning", min_width=124, pad_x=34)
        cam_w = max(
            self.ui.measure_button_width("CAM: MAP [C]", self.font, "map", min_width=155, pad_x=34),
            self.ui.measure_button_width("CAM: CAR [C]", self.font, "fullscreen", min_width=155, pad_x=34),
        )

        btn_y = panel_y + panel_h - 54
        strat_rect = pygame.Rect(info_x, btn_y, strat_w, 40)
        pit_rect = pygame.Rect(strat_rect.right + 10, btn_y, pit_w, 40)
        nitro_rect = pygame.Rect(pit_rect.right + 10, btn_y, nitro_w, 40)
        cam_rect = pygame.Rect(nitro_rect.right + 10, btn_y, cam_w, 40)

        return exit_rect, strat_rect, pit_rect, nitro_rect, cam_rect, gauge_scale, panel_y, panel_h, info_x

    def _trigger_nitro(self) -> None:
        if self.countdown_timer > 0 or self.engine.is_race_over:
            return
        if self.engine.trigger_nitro(racer_id=1):
            self.notification = "NITRO BOOST ACTIVATED! (1.5x speed, 2x fuel)"
            self.notification_timer = 2.5

    def _cycle_strategy(self) -> None:
        self.human_preset_idx = (self.human_preset_idx + 1) % len(self.human_presets)
        preset = self.human_presets[self.human_preset_idx]
        self.racers[0].strategyType = preset
        self.engine.replan_racer(1)
        self.notification = f"Strategy switched to {preset}!"
        self.notification_timer = 2.5

    def _request_pit(self) -> None:
        self.engine.replan_racer(1, force_refuel=True)
        self.notification = "Routing to nearest Fuel Station for pit stop!"
        self.notification_timer = 2.5

    def toggle_camera(self) -> None:
        """Toggles camera perspective between whole-map overview and player-follow zoom."""
        self.camera_follow = not self.camera_follow
        if self.camera_follow:
            self.cam_pos = self.engine.get_racer_position(1)
            self.notification = "Camera: FOLLOWING PLAYER [C]"
        else:
            self.notification = "Camera: WHOLE MAP [C]"
        self.notification_timer = 2.0

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.on_exit()
            elif event.key == pygame.K_SPACE:
                self._trigger_nitro()
            elif event.key == pygame.K_p:
                self._cycle_strategy()
            elif event.key == pygame.K_f:
                self._request_pit()
            elif event.key == pygame.K_c:
                self.toggle_camera()

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            surf = pygame.display.get_surface()
            sw, sh = surf.get_size() if surf else (1200, 800)
            if self._last_hud_rects:
                exit_rect, strat_rect, pit_rect, nitro_rect, cam_rect = self._last_hud_rects
            else:
                exit_rect, strat_rect, pit_rect, nitro_rect, cam_rect, *_ = self._compute_hud_layout(sw, sh)
            if exit_rect.collidepoint(mx, my):
                self.on_exit()
            elif strat_rect.collidepoint(mx, my):
                self._cycle_strategy()
            elif pit_rect.collidepoint(mx, my):
                self._request_pit()
            elif nitro_rect.collidepoint(mx, my):
                self._trigger_nitro()
            elif cam_rect.collidepoint(mx, my):
                self.toggle_camera()

    def update(self, dt: float) -> None:
        if self.countdown_timer > 0:
            if dt < self.countdown_timer:
                self.countdown_timer -= dt
                return
            rem = dt - self.countdown_timer
            self.countdown_timer = 0.0
            self.notification = "GO! Press SPACE for Nitro, C for Camera."
            self.notification_timer = 3.5
            if rem <= 0:
                return
            dt = rem

        if not self.engine.is_race_over:
            self.engine.update(dt)

            px, py = self.engine.get_racer_position(1)
            alpha = 1.0 - math.exp(-10.0 * max(0.0, dt))
            self.cam_pos = (
                self.cam_pos[0] + (px - self.cam_pos[0]) * alpha,
                self.cam_pos[1] + (py - self.cam_pos[1]) * alpha,
            )

            if self.notification_timer > 0:
                self.notification_timer -= dt
                if self.notification_timer <= 0:
                    self.notification = ""

            if self.engine.is_race_over:
                self.notification = ""
                self.notification_timer = 0.0
                self.on_race_finished(self.racers)

    def _draw_world(self, target_surf: pygame.Surface) -> None:
        target_surf.fill((18, 22, 28))
        self.renderer.draw_graph(target_surf, self.graph, show_labels=False)

        tw, th = target_surf.get_width(), target_surf.get_height()
        p1_screen_pos = None
        for idx, r in enumerate(self.racers):
            wx, wy = self.engine.get_racer_position(r.id)
            prev_x, prev_y = self.last_pos[r.id]
            dx, dy = wx - prev_x, wy - prev_y
            if abs(dx) > 0.01 or abs(dy) > 0.01:
                psx, psy = self.renderer.world_to_screen(prev_x, prev_y, tw, th)
                csx, csy = self.renderer.world_to_screen(wx, wy, tw, th)
                self.headings[r.id] = math.atan2(csy - psy, csx - psx)
            self.last_pos[r.id] = (wx, wy)

            if not r.isDNF:
                sx, sy = self.renderer.world_to_screen(wx, wy, tw, th)
                theta = self.headings[r.id]
                lane_off = LANE_OFFSETS[idx % len(LANE_OFFSETS)]
                target_ox = -math.sin(theta) * lane_off
                target_oy = math.cos(theta) * lane_off
                cur_ox, cur_oy = self.lane_vectors[r.id]
                cur_ox += (target_ox - cur_ox) * 0.25
                cur_oy += (target_oy - cur_oy) * 0.25
                self.lane_vectors[r.id] = (cur_ox, cur_oy)

                draw_x, draw_y = sx + cur_ox, sy + cur_oy
                self.renderer.draw_car(
                    target_surf, draw_x, draw_y,
                    heading_angle=theta,
                    racer_idx=idx,
                    nitro_active=(r.activeNitroRemaining > 0)
                )
                if r.isHuman:
                    p1_screen_pos = (draw_x, draw_y)

        if p1_screen_pos is not None:
            bob = math.sin(self.engine.sim_time * 6.0) * 3.0
            self.ui.draw_player_arrow(target_surf, p1_screen_pos[0], p1_screen_pos[1], bob_px=bob)

    def render(self, surface: pygame.Surface) -> None:
        if not self.camera_follow:
            self._draw_world(surface)
        else:
            if self._world_surf is None:
                surf = pygame.Surface((1200, 800))
                self._world_surf = surf.convert() if pygame.display.get_surface() is not None else surf
            self._draw_world(self._world_surf)

            sw, sh = surface.get_width(), surface.get_height()
            zoom = 2.05
            view_h = min(800.0, 800.0 / zoom)
            view_w = view_h * (sw / max(1, sh))
            if view_w > 1200.0:
                view_w = 1200.0
                view_h = min(800.0, view_w * (sh / max(1, sw)))

            cx = max(view_w * 0.5, min(1200.0 - view_w * 0.5, self.cam_pos[0]))
            cy = max(view_h * 0.5, min(800.0 - view_h * 0.5, self.cam_pos[1]))
            crop_rect = pygame.Rect(
                int(round(cx - view_w * 0.5)),
                int(round(cy - view_h * 0.5)),
                max(1, int(round(view_w))),
                max(1, int(round(view_h))),
            ).clip(pygame.Rect(0, 0, 1200, 800))
            cropped = self._world_surf.subsurface(crop_rect)
            pygame.transform.scale(cropped, (sw, sh), surface)

        self._render_hud(surface)
        self._render_center_overlay(surface)

    def _render_center_overlay(self, surface: pygame.Surface) -> None:
        """Draws pre-race 3-to-1 countdown or race FINISH banner centered on screen."""
        sw, sh = surface.get_width(), surface.get_height()

        if self.countdown_timer > 0:
            digit = min(3, max(1, math.ceil(self.countdown_timer)))
            digit_colors = {3: (240, 95, 95), 2: (247, 214, 90), 1: (115, 225, 130)}
            raw_num = self.ui.title_font.render(str(digit), False, digit_colors[digit])
            big_num = pygame.transform.scale(raw_num, (raw_num.get_width() * 2, raw_num.get_height() * 2))
            caption = self.font.render("GET READY", False, (220, 228, 242))

            pw = max(210, caption.get_width() + 56, big_num.get_width() + 72)
            ph = caption.get_height() + big_num.get_height() + 44
            panel = pygame.Rect(sw // 2 - pw // 2, sh // 2 - ph // 2, pw, ph)
            self.ui.draw_panel(surface, panel, theme="dark")
            surface.blit(caption, (panel.centerx - caption.get_width() // 2, panel.y + 16))
            surface.blit(big_num, (panel.centerx - big_num.get_width() // 2, panel.y + 24 + caption.get_height()))
            return

        if self.engine.is_race_over:
            raw_fin = self.ui.title_font.render("FINISH", False, (247, 214, 90))
            big_fin = pygame.transform.scale(raw_fin, (raw_fin.get_width() * 2, raw_fin.get_height() * 2))

            ranked = sorted(self.racers, key=lambda r: (0 if r.isFinished else 1, -r.lap, -r.nextCheckpoint, r.totalTime))
            winner_line = self.font.render(f"WINNER: {ranked[0].name}", False, (240, 245, 255))
            hint_line = self.small_font.render("Click EXIT or press ESC for Standings", False, (205, 212, 228))

            pw = max(360, big_fin.get_width() + 72, winner_line.get_width() + 56, hint_line.get_width() + 56)
            ph = big_fin.get_height() + winner_line.get_height() + hint_line.get_height() + 62
            panel = pygame.Rect(sw // 2 - pw // 2, sh // 2 - ph // 2, pw, ph)
            self.ui.draw_panel(surface, panel, theme="gold")
            surface.blit(big_fin, (panel.centerx - big_fin.get_width() // 2, panel.y + 18))
            y_win = panel.y + 28 + big_fin.get_height()
            surface.blit(winner_line, (panel.centerx - winner_line.get_width() // 2, y_win))
            surface.blit(hint_line, (panel.centerx - hint_line.get_width() // 2, y_win + winner_line.get_height() + 10))

    def _render_hud(self, surface: pygame.Surface) -> None:
        sw, sh = surface.get_width(), surface.get_height()
        mx, my = pygame.mouse.get_pos()

        exit_rect, strat_rect, pit_rect, nitro_rect, cam_rect, gauge_scale, panel_y, panel_h, info_x = self._compute_hud_layout(sw, sh)
        self._last_hud_rects = (exit_rect, strat_rect, pit_rect, nitro_rect, cam_rect)

        # Top-left EXIT button
        self.ui.draw_button(surface, exit_rect, "EXIT", self.font, theme="crimson",
                            state="hover" if exit_rect.collidepoint(mx, my) else "normal", icon="close")

        # Top-left Time & Circuit Panel
        timer_txt = self.font.render(f"TIME {self.engine.sim_time:5.1f}s  |  {self.graph.name}", False, (245, 248, 255))
        timer_box = pygame.Rect(exit_rect.right + 12, 16, timer_txt.get_width() + 34, 44)
        self.ui.draw_panel(surface, timer_box, theme="dark")
        surface.blit(timer_txt, (timer_box.x + 17, timer_box.centery - timer_txt.get_height() // 2))

        # Top-right Live Standings Panel
        ranked = sorted(self.racers, key=lambda r: (-r.lap, -r.nextCheckpoint, r.totalTime))
        stand_rows = []
        max_row_w = self.font.size("LIVE STANDINGS")[0] + 44
        for i, r in enumerate(ranked):
            status = "DNF" if r.isDNF else ("FIN" if r.isFinished else f"L{r.lap+1} C{r.nextCheckpoint}")
            r_str = f"{i+1}. {r.name} ({status})"
            stand_rows.append((r, r_str))
            max_row_w = max(max_row_w, self.font.size(r_str)[0] + 46)

        lb_w = max(290, max_row_w + 18)
        lb_panel = pygame.Rect(sw - lb_w - 18, 16, lb_w, 184)
        self.ui.draw_panel(surface, lb_panel, theme="dark")

        bars_icon = self.ui.get_icon("bars", 20)
        if bars_icon:
            surface.blit(bars_icon, (lb_panel.x + 16, lb_panel.y + 16))
        hdr_surf = self.font.render("LIVE STANDINGS", False, (247, 214, 90))
        surface.blit(hdr_surf, (lb_panel.x + 44, lb_panel.y + 15))

        for i, (r, r_str) in enumerate(stand_rows):
            pos_color = RACER_COLORS[(r.id - 1) % len(RACER_COLORS)]
            ry = lb_panel.y + 52 + i * 30
            pygame.draw.rect(surface, pos_color, (lb_panel.x + 16, ry + 4, 10, 14), border_radius=2)
            surface.blit(self.font.render(r_str, False, (235, 240, 248)), (lb_panel.x + 34, ry))

        # Top-center Race Progress Bar (fits strictly between timer_box and lb_panel)
        prog_left = timer_box.right + 14
        prog_right = lb_panel.left - 14
        if prog_right - prog_left >= 250:
            prog_rect = pygame.Rect(prog_left, 16, min(480, prog_right - prog_left), 44)
            self.ui.draw_race_progress(surface, prog_rect, self.racers, self.engine.total_laps, self.engine.num_checkpoints)

        # Bottom-left Telemetry Panel sized cleanly around its controls
        p1 = self.racers[0]
        panel_w = max(520, cam_rect.right - 18 + 20)
        tele_panel = pygame.Rect(18, panel_y, panel_w, panel_h)
        self.ui.draw_panel(surface, tele_panel, theme="dark")

        gauge_x = tele_panel.x + 16
        gauge_y = tele_panel.y + (tele_panel.height - 80 * gauge_scale) // 2
        self.ui.draw_fuel_gauge(surface, gauge_x, gauge_y, p1.fuel, scale=gauge_scale)

        lap_info = f"LAP {min(p1.lap + 1, self.engine.total_laps)}/{self.engine.total_laps}   CP {p1.nextCheckpoint}/{self.engine.num_checkpoints}"
        surface.blit(self.font.render(lap_info, False, (181, 236, 245)), (info_x, tele_panel.y + 18))

        fuel_col = (143, 209, 100) if p1.fuel >= 30.0 else (240, 95, 80)
        fuel_lbl = self.font.render(f"FUEL: {int(round(p1.fuel))}%", False, fuel_col)
        surface.blit(fuel_lbl, (info_x, tele_panel.y + 54))

        nitro_lbl_x = info_x + fuel_lbl.get_width() + 24
        nitro_lbl = self.font.render("NITRO:", False, (247, 214, 90))
        surface.blit(nitro_lbl, (nitro_lbl_x, tele_panel.y + 54))
        bolt = self.ui.get_icon("lightning", 20)
        bx_start = nitro_lbl_x + nitro_lbl.get_width() + 8
        for c in range(3):
            bx = bx_start + c * 24
            by = tele_panel.y + 54
            if c < p1.nitroCharges and bolt is not None:
                surface.blit(bolt, (bx, by))
            else:
                pygame.draw.rect(surface, (65, 70, 90), (bx + 2, by + 2, 16, 16), width=1, border_radius=3)

        self.ui.draw_button(surface, strat_rect, f"{p1.strategyType} [P]", self.font, theme="dark",
                            state="hover" if strat_rect.collidepoint(mx, my) else "normal", icon="cycle")
        self.ui.draw_button(surface, pit_rect, "PIT [F]", self.font, theme="gold",
                            state="hover" if pit_rect.collidepoint(mx, my) else "normal", icon="undo")
        self.ui.draw_button(surface, nitro_rect, "NITRO", self.font, theme="crimson",
                            state="hover" if nitro_rect.collidepoint(mx, my) else "normal", icon="lightning")
        cam_lbl = "CAM: CAR [C]" if self.camera_follow else "CAM: MAP [C]"
        cam_icon = "fullscreen" if self.camera_follow else "map"
        cam_theme = "gold" if self.camera_follow else "stone"
        self.ui.draw_button(surface, cam_rect, cam_lbl, self.font, theme=cam_theme,
                            state="hover" if cam_rect.collidepoint(mx, my) else "normal", icon=cam_icon)

        # Event Toast Notification (keep clear of LIVE STANDINGS panel)
        if self.notification:
            txt_toast = self.font.render(self.notification, False, (255, 255, 255))
            tw = min(max(360, txt_toast.get_width() + 40), max(360, lb_panel.left - 32))
            tx = max(18, min(sw // 2 - tw // 2, lb_panel.left - tw - 14))
            toast = pygame.Rect(tx, 74, tw, 44)
            self.ui.draw_panel(surface, toast, theme="crimson")
            surface.blit(txt_toast, (toast.centerx - txt_toast.get_width() // 2, toast.centery - txt_toast.get_height() // 2))
