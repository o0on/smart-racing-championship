"""
Screen 3: Racing Screen
Top-down live 2D racing with procedural cars, real-time graph dynamics,
min-heap event queue processing, deterministic AI opponents, and player telemetry HUD.
"""

import pygame
import math
from typing import Callable, List, Optional
from src.core.graph import TrackGraph
from src.core.models import Racer, EventType
from src.core.event_queue import EventQueue
from src.simulation.race_engine import RaceEngine
from src.ui.renderer import TrackRenderer, RACER_COLORS


class RacingScreen:
    def __init__(self, 
                 graph: TrackGraph, 
                 renderer: TrackRenderer, 
                 on_race_finished: Callable[[List[Racer]], None],
                 on_exit: Callable[[], None],
                 font: pygame.font.Font,
                 small_font: pygame.font.Font,
                 total_laps: int = 2):
        self.graph = graph
        self.renderer = renderer
        self.on_race_finished = on_race_finished
        self.on_exit = on_exit
        self.font = font
        self.small_font = small_font

        # Create racers: 1 Human + 3 Deterministic AI Opponents
        self.racers = [
            Racer(id=1, name="Player 1 (Human)", isHuman=True, strategyType="shortcut_seeker", currentVertex=1),
            Racer(id=2, name="Rival Alpha (Main)", isHuman=False, strategyType="fixed_main", currentVertex=1),
            Racer(id=3, name="Rival Beta (Shortcut)", isHuman=False, strategyType="shortcut_seeker", currentVertex=1),
            Racer(id=4, name="Rival Gamma (Dist)", isHuman=False, strategyType="shortest_distance", currentVertex=1),
        ]

        # Setup Event Queue with predefined race events (Section 4.5)
        self.event_queue = EventQueue()
        self.event_queue.schedule("block_1", EventType.ROAD_BLOCKAGE, trigger_time=8.0, priority=1, target=5, duration=15.0)
        self.event_queue.schedule("oil_1", EventType.OIL_SPILL, trigger_time=14.0, priority=3, target=8, duration=18.0)
        self.event_queue.schedule("sc_toggle", EventType.SHORTCUT_TOGGLE, trigger_time=20.0, priority=2, target=16)

        self.engine = RaceEngine(
            graph=self.graph, 
            racers=self.racers, 
            total_laps=total_laps, 
            event_queue=self.event_queue
        )
        self.last_pos = {r.id: (0.0, 0.0) for r in self.racers}
        self.headings = {r.id: 0.0 for r in self.racers}
        self.notification: str = "Race Started! Press SPACE for Nitro boost."
        self.notification_timer: float = 4.0

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.on_exit()
            elif event.key == pygame.K_SPACE:
                # Human racer triggers nitro
                success = self.engine.trigger_nitro(racer_id=1)
                if success:
                    self.notification = "NITRO BOOST ACTIVATED! (1.5x speed, 2x fuel)"
                    self.notification_timer = 2.5

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            # Exit button
            if pygame.Rect(20, 20, 90, 32).collidepoint(mx, my):
                self.on_exit()

    def update(self, dt: float) -> None:
        if not self.engine.is_race_over:
            self.engine.update(dt)

            # Update notifications
            if self.notification_timer > 0:
                self.notification_timer -= dt
                if self.notification_timer <= 0:
                    self.notification = ""

            # Check if finished
            if self.engine.is_race_over:
                self.notification = "RACE FINISHED! Check Championship Standings."
                self.notification_timer = 10.0
                self.on_race_finished(self.racers)

    def render(self, surface: pygame.Surface) -> None:
        surface.fill((18, 22, 28))

        # 1. Render Track Network
        self.renderer.draw_graph(surface, self.graph, show_labels=False)

        # 2. Render Racers
        for idx, r in enumerate(self.racers):
            x, y = self.engine.get_racer_position(r.id)
            prev_x, prev_y = self.last_pos[r.id]
            dx, dy = x - prev_x, y - prev_y
            if abs(dx) > 0.01 or abs(dy) > 0.01:
                self.headings[r.id] = math.atan2(dy, dx)
            self.last_pos[r.id] = (x, y)

            if not r.isDNF:
                self.renderer.draw_car(
                    surface, x, y, 
                    heading_angle=self.headings[r.id], 
                    racer_idx=idx, 
                    nitro_active=(r.activeNitroRemaining > 0)
                )

        # 3. HUD Overlays
        self._render_hud(surface)

    def _render_hud(self, surface: pygame.Surface) -> None:
        # Back button
        back_rect = pygame.Rect(20, 20, 90, 32)
        pygame.draw.rect(surface, (40, 50, 70), back_rect, border_radius=6)
        txt = self.font.render("EXIT", True, (255, 255, 255))
        surface.blit(txt, (back_rect.centerx - txt.get_width() // 2, back_rect.centery - txt.get_height() // 2))

        # Timer & Track info
        timer_txt = self.font.render(f"TIME: {self.engine.sim_time:.2f} s | {self.graph.name}", True, (255, 255, 255))
        surface.blit(timer_txt, (130, 26))

        # Telemetry Panel for Human Racer (P1)
        p1 = self.racers[0]
        tele_panel = pygame.Rect(20, surface.get_height() - 110, 360, 90)
        pygame.draw.rect(surface, (25, 32, 45, 220), tele_panel, border_radius=8)
        pygame.draw.rect(surface, (50, 70, 95), tele_panel, width=2, border_radius=8)

        # Lap and Checkpoint
        lap_info = f"LAP: {min(p1.lap + 1, self.engine.total_laps)} / {self.engine.total_laps}   CP: {p1.nextCheckpoint} / {self.engine.num_checkpoints}"
        surface.blit(self.font.render(lap_info, True, (0, 220, 255)), (tele_panel.x + 15, tele_panel.y + 10))

        # Fuel Bar
        surface.blit(self.small_font.render(f"FUEL: {p1.fuel:.1f}%", True, (220, 220, 220)), (tele_panel.x + 15, tele_panel.y + 40))
        bar_bg = pygame.Rect(tele_panel.x + 95, tele_panel.y + 42, 160, 14)
        pygame.draw.rect(surface, (40, 45, 55), bar_bg, border_radius=4)
        fuel_w = int((max(0.0, p1.fuel) / 100.0) * 160)
        fuel_color = (46, 204, 113) if p1.fuel > 30 else (231, 76, 60)
        pygame.draw.rect(surface, fuel_color, (bar_bg.x, bar_bg.y, fuel_w, bar_bg.height), border_radius=4)

        # Nitro Charges
        nitro_txt = f"NITRO: {p1.nitroCharges} Charges [SPACE]"
        surface.blit(self.small_font.render(nitro_txt, True, (241, 196, 15)), (tele_panel.x + 15, tele_panel.y + 64))

        # Leaderboard Panel on Top Right
        lb_panel = pygame.Rect(surface.get_width() - 280, 20, 260, 160)
        pygame.draw.rect(surface, (25, 32, 45), lb_panel, border_radius=8)
        pygame.draw.rect(surface, (50, 70, 95), lb_panel, width=2, border_radius=8)

        surface.blit(self.font.render("LIVE STANDINGS", True, (255, 255, 255)), (lb_panel.x + 15, lb_panel.y + 10))
        
        # Sort racers by (lap desc, nextCheckpoint desc, totalTime asc)
        ranked = sorted(self.racers, key=lambda r: (-r.lap, -r.nextCheckpoint, r.totalTime))
        for i, r in enumerate(ranked):
            pos_color = RACER_COLORS[(r.id - 1) % len(RACER_COLORS)]
            status = "DNF" if r.isDNF else ("FIN" if r.isFinished else f"L{r.lap+1} C{r.nextCheckpoint}")
            r_str = f"{i+1}. {r.name[:12]} ({status})"
            surface.blit(self.small_font.render(r_str, True, pos_color), (lb_panel.x + 15, lb_panel.y + 40 + i * 26))

        # Event Toast notification
        if self.notification:
            toast = pygame.Rect(surface.get_width() // 2 - 250, 80, 500, 36)
            pygame.draw.rect(surface, (220, 100, 0), toast, border_radius=6)
            txt_toast = self.font.render(self.notification, True, (255, 255, 255))
            surface.blit(txt_toast, (toast.centerx - txt_toast.get_width() // 2, toast.centery - txt_toast.get_height() // 2))
