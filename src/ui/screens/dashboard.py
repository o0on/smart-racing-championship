"""
Screen 5: Championship Dashboard
Pixel-UI redesigned standings screen featuring Trophy icons, dynamically sized
9-slice sorting tabs, and uniform PixelSeries typography.
"""

import pygame
from typing import Callable, List, Optional
from src.simulation.championship import ChampionshipManager
from src.core.models import ChampionshipEntry
from src.algorithms.sorting import SortStats
from src.ui.theme import PixelUI


class DashboardScreen:
    def __init__(self,
                 champ_manager: ChampionshipManager,
                 on_back: Callable[[], None],
                 on_next_race: Callable[[], None],
                 font,
                 big_font,
                 small_font,
                 ui: Optional[PixelUI] = None):
        self.champ_manager = champ_manager
        self.on_back = on_back
        self.on_next_race = on_next_race
        self.ui = ui if ui is not None else PixelUI()
        self.font = self.ui.font if font is None else font
        self.big_font = self.ui.title_font if big_font is None else big_font
        self.small_font = self.ui.small_font if small_font is None else small_font

        self.sort_algo = "merge"
        self.k_val = 3
        self.standings: List[ChampionshipEntry] = []
        self.last_stats: Optional[SortStats] = None

        self.update_standings()

    def update_standings(self) -> None:
        if self.sort_algo == "top_k":
            self.standings, self.last_stats = self.champ_manager.get_top_k(self.k_val)
        else:
            self.standings, self.last_stats = self.champ_manager.get_standings(self.sort_algo)

    def _header_rects(self, sw: int):
        menu_w = self.ui.measure_button_width("MENU", self.font, "home", min_width=130)
        next_w = self.ui.measure_button_width("NEXT RACE", self.font, "fast_forward", min_width=175)
        menu_rect = pygame.Rect(30, 18, menu_w, 46)
        next_rect = pygame.Rect(sw - next_w - 30, 18, next_w, 46)
        return menu_rect, next_rect

    def _tab_rects(self):
        algos = ["merge", "quick", "heap", "top_k"]
        labels = ["Merge Sort", "Quick Sort", "Heap Sort", f"Top-{self.k_val} Heap"]
        rects = []
        x = 30
        for algo, lbl in zip(algos, labels):
            icon = "bars" if algo == "top_k" else "swap"
            w = self.ui.measure_button_width(lbl, self.font, icon, min_width=170, pad_x=36)
            rects.append((algo, lbl, pygame.Rect(x, 84, w, 44)))
            x += w + 12
        return rects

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
            surf = pygame.display.get_surface()
            sw = surf.get_width() if surf else 1200
            menu_rect, next_rect = self._header_rects(sw)
            if menu_rect.collidepoint(mx, my):
                self.on_back()
                return
            if next_rect.collidepoint(mx, my):
                self.on_next_race()
                return

            for algo, _, btn_rect in self._tab_rects():
                if btn_rect.collidepoint(mx, my):
                    self.sort_algo = algo
                    self.update_standings()
                    return

    def render(self, surface: pygame.Surface) -> None:
        surface.fill((20, 14, 26))
        sw, sh = surface.get_size()
        mx, my = pygame.mouse.get_pos()

        menu_rect, next_rect = self._header_rects(sw)
        self.ui.draw_button(surface, menu_rect, "MENU", self.font, theme="crimson",
                            state="hover" if menu_rect.collidepoint(mx, my) else "normal", icon="home")
        self.ui.draw_button(surface, next_rect, "NEXT RACE", self.font, theme="gold",
                            state="hover" if next_rect.collidepoint(mx, my) else "normal", icon="fast_forward")

        title = self.big_font.render("CHAMPIONSHIP STANDINGS", False, (247, 214, 90))
        title_shadow = self.big_font.render("CHAMPIONSHIP STANDINGS", False, (43, 30, 47))
        tx = sw // 2 - title.get_width() // 2
        surface.blit(title_shadow, (tx + 2, 22))
        surface.blit(title, (tx, 20))

        # Sorting Algorithm Selector Tabs
        for algo, lbl, btn_rect in self._tab_rects():
            active = self.sort_algo == algo
            theme = "gold" if active else "stone"
            state = "pressed" if active else ("hover" if btn_rect.collidepoint(mx, my) else "normal")
            icon = "bars" if algo == "top_k" else "swap"
            self.ui.draw_button(surface, btn_rect, lbl, self.font, theme=theme, state=state, icon=icon)

        # Leaderboard Table Card
        card = pygame.Rect(30, 144, sw - 60, sh - 222)
        self.ui.draw_panel(surface, card, theme="dark")

        headers = ["POS", "RACER NAME", "POINTS", "WINS", "FINISH SUM", "BEST LAP", "ID"]
        col_fracs = [0.03, 0.13, 0.38, 0.49, 0.59, 0.76, 0.90]
        cols_x = [card.x + int(card.width * f) for f in col_fracs]

        for h_lbl, x in zip(headers, cols_x):
            surface.blit(self.font.render(h_lbl, False, (247, 214, 90)), (x, card.y + 22))

        pygame.draw.line(surface, (85, 75, 115), (card.x + 20, card.y + 58), (card.right - 20, card.y + 58), 2)

        row_y = card.y + 78
        podium_icons = ["trophy1", "trophy2", "trophy3"]
        for pos, entry in enumerate(self.standings, start=1):
            row_color = (247, 214, 90) if pos == 1 else ((225, 230, 240) if pos == 2 else ((220, 145, 75) if pos == 3 else (195, 205, 220)))
            lap_str = f"{entry.bestFastestLap:.2f} s" if entry.bestFastestLap != float('inf') else "N/A"

            if pos <= 3:
                t_icon = self.ui.get_icon(podium_icons[pos - 1], 22)
                if t_icon:
                    surface.blit(t_icon, (cols_x[0] - 4, row_y))
            surface.blit(self.font.render(f"#{pos}", False, row_color), (cols_x[0] + 24, row_y))

            p_idx = entry.racerId - 1
            if 0 <= p_idx < len(self.ui.portraits):
                portrait = pygame.transform.scale(self.ui.portraits[p_idx], (26, 26))
                surface.blit(portrait, (cols_x[1] - 34, row_y - 2))

            surface.blit(self.font.render(entry.racerName, False, row_color), (cols_x[1], row_y))
            surface.blit(self.font.render(str(entry.totalPoints), False, (255, 255, 255)), (cols_x[2], row_y))
            surface.blit(self.font.render(str(entry.wins), False, (255, 255, 255)), (cols_x[3], row_y))
            surface.blit(self.font.render(str(entry.sumOfFinishPositions), False, (255, 255, 255)), (cols_x[4], row_y))
            surface.blit(self.font.render(lap_str, False, (255, 255, 255)), (cols_x[5], row_y))
            surface.blit(self.font.render(str(entry.racerId), False, (165, 175, 195)), (cols_x[6], row_y))

            row_y += 52

        if self.last_stats:
            stats_txt = f"Algorithm: {self.last_stats.algorithm}   |   Comparisons: {self.last_stats.comparisons}   |   Swaps: {self.last_stats.swaps}   |   Time: {self.last_stats.runtime_ms:.3f} ms"
            footer_rect = pygame.Rect(30, sh - 60, sw - 60, 42)
            self.ui.draw_panel(surface, footer_rect, theme="dark")
            surf_txt = self.font.render(stats_txt, False, (143, 209, 100))
            surface.blit(surf_txt, (footer_rect.x + 20, footer_rect.centery - surf_txt.get_height() // 2))
