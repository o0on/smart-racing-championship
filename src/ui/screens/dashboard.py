"""
Screen 5: Championship Dashboard
Displays race results, cumulative leaderboard standings, algorithm benchmarking stats
(Merge Sort, Quick Sort, Heap Sort), and Top-k heap retrieval matching Section 4.6 & 5.5.
"""

import pygame
from typing import Callable, List, Optional
from src.simulation.championship import ChampionshipManager
from src.core.models import ChampionshipEntry
from src.algorithms.sorting import SortStats


class DashboardScreen:
    def __init__(self, 
                 champ_manager: ChampionshipManager, 
                 on_back: Callable[[], None],
                 on_next_race: Callable[[], None],
                 font: pygame.font.Font,
                 big_font: pygame.font.Font,
                 small_font: pygame.font.Font):
        self.champ_manager = champ_manager
        self.on_back = on_back
        self.on_next_race = on_next_race
        self.font = font
        self.big_font = big_font
        self.small_font = small_font

        self.sort_algo = "merge"  # "merge", "quick", "heap", "top_k"
        self.k_val = 3
        self.standings: List[ChampionshipEntry] = []
        self.last_stats: Optional[SortStats] = None

        self.update_standings()

    def update_standings(self) -> None:
        if self.sort_algo == "top_k":
            self.standings, self.last_stats = self.champ_manager.get_top_k(self.k_val)
        else:
            self.standings, self.last_stats = self.champ_manager.get_standings(self.sort_algo)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.on_back()
            elif event.key == pygame.K_1:
                self.sort_algo = "merge"
                self.update_standings()
            elif event.key == pygame.K_2:
                self.sort_algo = "quick"
                self.update_standings()
            elif event.key == pygame.K_3:
                self.sort_algo = "heap"
                self.update_standings()
            elif event.key == pygame.K_4:
                self.sort_algo = "top_k"
                self.update_standings()

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            # Back button
            if pygame.Rect(30, 20, 100, 36).collidepoint(mx, my):
                self.on_back()
                return

            # Next Race button
            if pygame.Rect(surface_width := 1200 - 180, 20, 150, 36).collidepoint(mx, my):
                self.on_next_race()
                return

            # Algorithm buttons
            algos = ["merge", "quick", "heap", "top_k"]
            labels = ["Merge Sort", "Quick Sort", "Heap Sort", f"Top-{self.k_val} Heap"]
            for i, algo in enumerate(algos):
                btn_rect = pygame.Rect(30 + i * 160, 80, 140, 34)
                if btn_rect.collidepoint(mx, my):
                    self.sort_algo = algo
                    self.update_standings()
                    return

    def render(self, surface: pygame.Surface) -> None:
        surface.fill((16, 20, 26))

        # Header Buttons
        pygame.draw.rect(surface, (40, 50, 70), (30, 20, 100, 36), border_radius=6)
        surface.blit(self.font.render("< MENU", True, (255, 255, 255)), (48, 26))

        pygame.draw.rect(surface, (30, 100, 60), (surface.get_width() - 180, 20, 150, 36), border_radius=6)
        surface.blit(self.font.render("NEXT RACE >", True, (255, 255, 255)), (surface.get_width() - 165, 26))

        # Title
        title = self.big_font.render("CHAMPIONSHIP STANDINGS", True, (0, 220, 255))
        surface.blit(title, (surface.get_width() // 2 - title.get_width() // 2, 20))

        # Sorting Algorithm Selector Tabs
        algos = ["merge", "quick", "heap", "top_k"]
        labels = ["Merge Sort", "Quick Sort", "Heap Sort", f"Top-{self.k_val} Heap"]
        for i, (algo, lbl) in enumerate(zip(algos, labels)):
            is_active = (self.sort_algo == algo)
            btn_rect = pygame.Rect(30 + i * 160, 80, 140, 34)
            color = (0, 140, 200) if is_active else (30, 38, 52)
            pygame.draw.rect(surface, color, btn_rect, border_radius=6)
            txt = self.small_font.render(lbl, True, (255, 255, 255))
            surface.blit(txt, (btn_rect.centerx - txt.get_width() // 2, btn_rect.centery - txt.get_height() // 2))

        # Leaderboard Table Card
        card = pygame.Rect(30, 130, surface.get_width() - 60, 480)
        pygame.draw.rect(surface, (22, 28, 38), card, border_radius=10)
        pygame.draw.rect(surface, (45, 60, 85), card, width=2, border_radius=10)

        # Table Header
        headers = ["POS", "RACER NAME", "POINTS", "WINS", "SUM OF FINISHES", "BEST LAP", "ID"]
        cols_x = [card.x + 30, card.x + 110, card.x + 380, card.x + 500, card.x + 630, card.x + 830, card.x + 980]

        for h, x in zip(headers, cols_x):
            surface.blit(self.font.render(h, True, (0, 220, 255)), (x, card.y + 20))

        pygame.draw.line(surface, (50, 65, 90), (card.x + 20, card.y + 55), (card.x + card.width - 20, card.y + 55), 2)

        # Table Rows
        row_y = card.y + 70
        for pos, entry in enumerate(self.standings, start=1):
            row_color = (255, 215, 0) if pos == 1 else ((220, 220, 220) if pos == 2 else ((205, 127, 50) if pos == 3 else (180, 190, 205)))
            lap_str = f"{entry.bestFastestLap:.2f} s" if entry.bestFastestLap != float('inf') else "N/A"

            surface.blit(self.font.render(f"#{pos}", True, row_color), (cols_x[0], row_y))
            surface.blit(self.font.render(entry.racerName, True, row_color), (cols_x[1], row_y))
            surface.blit(self.font.render(str(entry.totalPoints), True, (255, 255, 255)), (cols_x[2], row_y))
            surface.blit(self.font.render(str(entry.wins), True, (255, 255, 255)), (cols_x[3], row_y))
            surface.blit(self.font.render(str(entry.sumOfFinishPositions), True, (255, 255, 255)), (cols_x[4], row_y))
            surface.blit(self.font.render(lap_str, True, (255, 255, 255)), (cols_x[5], row_y))
            surface.blit(self.font.render(str(entry.racerId), True, (150, 160, 180)), (cols_x[6], row_y))

            row_y += 45

        # Footer Stats / Operation Counters (Experiment 5 verification)
        if self.last_stats:
            stats_txt = f"Algorithm: {self.last_stats.algorithm} | Comparisons: {self.last_stats.comparisons} | Swaps: {self.last_stats.swaps} | Time: {self.last_stats.runtime_ms:.3f} ms"
            surface.blit(self.font.render(stats_txt, True, (100, 220, 160)), (35, surface.get_height() - 40))
