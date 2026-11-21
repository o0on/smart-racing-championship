"""
Main Pygame Application and Screen Router for Smart Racing Championship.
Orchestrates screen transitions, championship series, and game loop.
"""

import pygame
import sys
from typing import Dict, Any, List
from src.core.models import Racer
from src.data.circuits import build_monza_circuit, build_alpine_circuit, build_cyber_circuit
from src.simulation.championship import ChampionshipManager
from src.ui.renderer import TrackRenderer
from src.ui.screens.main_menu import MainMenuScreen
from src.ui.screens.track_explorer import TrackExplorerScreen
from src.ui.screens.racing_screen import RacingScreen
from src.ui.screens.algorithm_lab import AlgorithmLabScreen
from src.ui.screens.dashboard import DashboardScreen


class SmartRacingApp:
    def __init__(self, width: int = 1200, height: int = 800):
        pygame.init()
        pygame.font.init()
        pygame.display.set_caption("Smart Racing Championship: The Algorithmic Racing Challenge")

        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height))
        self.clock = pygame.time.Clock()

        # Fonts
        self.big_font = pygame.font.SysFont("Arial", 32, bold=True)
        self.font = pygame.font.SysFont("Arial", 18, bold=True)
        self.small_font = pygame.font.SysFont("Arial", 14)

        self.renderer = TrackRenderer(font=self.font, small_font=self.small_font)

        # Predefined Championship Circuits
        self.circuits = [
            build_monza_circuit(),
            build_alpine_circuit(),
            build_cyber_circuit(),
        ]
        self.current_circuit_idx = 0

        # Championship Racers
        self.racers = [
            Racer(id=1, name="Player 1 (Human)", isHuman=True, strategyType="shortcut_seeker", currentVertex=1),
            Racer(id=2, name="Rival Alpha", isHuman=False, strategyType="fixed_main", currentVertex=1),
            Racer(id=3, name="Rival Beta", isHuman=False, strategyType="shortcut_seeker", currentVertex=1),
            Racer(id=4, name="Rival Gamma", isHuman=False, strategyType="shortest_distance", currentVertex=1),
        ]
        self.champ_manager = ChampionshipManager(self.racers)

        # Current screen state: "MAIN_MENU", "TRACK_EXPLORER", "RACING", "ALGORITHM_LAB", "DASHBOARD"
        self.state = "MAIN_MENU"
        self.current_screen = MainMenuScreen(self.navigate, self.font, self.big_font)

    def navigate(self, action: str, params: Dict[str, Any]) -> None:
        """Transitions between the 5 required GUI screens."""
        if action == "SELECT_CIRCUIT_CHAMPIONSHIP" or action == "START_QUICK_RACE":
            self.current_circuit_idx = 0 if action == "START_QUICK_RACE" else self.current_circuit_idx
            self.start_race()

        elif action == "TRACK_EXPLORER":
            self.state = "TRACK_EXPLORER"
            curr_graph = self.circuits[self.current_circuit_idx]
            self.current_screen = TrackExplorerScreen(
                curr_graph, self.renderer, 
                on_back=lambda: self.navigate("MAIN_MENU", {}),
                font=self.font, small_font=self.small_font
            )

        elif action == "ALGORITHM_LAB":
            self.state = "ALGORITHM_LAB"
            curr_graph = self.circuits[self.current_circuit_idx]
            self.current_screen = AlgorithmLabScreen(
                curr_graph, self.renderer,
                on_back=lambda: self.navigate("MAIN_MENU", {}),
                font=self.font, small_font=self.small_font
            )

        elif action == "DASHBOARD":
            self.state = "DASHBOARD"
            self.current_screen = DashboardScreen(
                self.champ_manager,
                on_back=lambda: self.navigate("MAIN_MENU", {}),
                on_next_race=self.on_next_race_clicked,
                font=self.font, big_font=self.big_font, small_font=self.small_font
            )

        elif action == "MAIN_MENU":
            self.state = "MAIN_MENU"
            self.current_screen = MainMenuScreen(self.navigate, self.font, self.big_font)

    def start_race(self) -> None:
        self.state = "RACING"
        curr_graph = self.circuits[self.current_circuit_idx].copy()
        self.current_screen = RacingScreen(
            graph=curr_graph,
            renderer=self.renderer,
            on_race_finished=self.on_race_finished,
            on_exit=lambda: self.navigate("MAIN_MENU", {}),
            font=self.font,
            small_font=self.small_font,
            total_laps=2
        )

    def on_race_finished(self, racers: List[Racer]) -> None:
        # Record race results in championship manager
        if hasattr(self.current_screen, "engine"):
            results = self.current_screen.engine.compute_race_results(race_id=self.current_circuit_idx + 1)
            self.champ_manager.record_race_results(results)

    def on_next_race_clicked(self) -> None:
        self.current_circuit_idx = (self.current_circuit_idx + 1) % len(self.circuits)
        self.start_race()

    def run(self) -> None:
        running = True
        while running:
            dt = self.clock.tick(60) / 1000.0  # Cap at 60 FPS

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                else:
                    self.current_screen.handle_event(event)

            if hasattr(self.current_screen, "update"):
                self.current_screen.update(dt)

            self.current_screen.render(self.screen)
            pygame.display.flip()

        pygame.quit()
        sys.exit(0)
