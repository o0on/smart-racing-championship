"""
Screen 1: Main Menu
Allows navigation to Championship, Quick Race, Algorithm Lab, or Instructions.
"""

import pygame
from typing import Callable, Dict, Any


class MainMenuScreen:
    def __init__(self, on_navigate: Callable[[str, Dict[str, Any]], None], font: pygame.font.Font, big_font: pygame.font.Font):
        self.on_navigate = on_navigate
        self.font = font
        self.big_font = big_font

        # Menu options
        self.buttons = [
            ("Start Championship", "SELECT_CIRCUIT_CHAMPIONSHIP"),
            ("Quick Race (Monza)", "START_QUICK_RACE"),
            ("Track Explorer & Route Planner", "TRACK_EXPLORER"),
            ("Algorithm Lab & Visualizer", "ALGORITHM_LAB"),
            ("Championship Dashboard", "DASHBOARD"),
        ]
        self.selected_idx = 0

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected_idx = (self.selected_idx - 1) % len(self.buttons)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected_idx = (self.selected_idx + 1) % len(self.buttons)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                _, action = self.buttons[self.selected_idx]
                self.on_navigate(action, {})

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            for i, (label, action) in enumerate(self.buttons):
                rect = pygame.Rect(450, 300 + i * 70, 380, 50)
                if rect.collidepoint(mx, my):
                    self.selected_idx = i
                    self.on_navigate(action, {})

    def render(self, surface: pygame.Surface) -> None:
        surface.fill((15, 18, 24))

        # Title
        title = self.big_font.render("SMART RACING CHAMPIONSHIP", True, (0, 220, 255))
        sub = self.font.render("The Algorithmic Racing Challenge | DAA Project", True, (160, 175, 200))
        surface.blit(title, (surface.get_width() // 2 - title.get_width() // 2, 100))
        surface.blit(sub, (surface.get_width() // 2 - sub.get_width() // 2, 160))

        # Buttons
        mx, my = pygame.mouse.get_pos()
        for i, (label, action) in enumerate(self.buttons):
            rect = pygame.Rect(450, 270 + i * 65, 380, 50)
            is_hovered = rect.collidepoint(mx, my) or (i == self.selected_idx)

            bg_color = (35, 75, 120) if is_hovered else (25, 32, 45)
            border_color = (0, 220, 255) if is_hovered else (50, 65, 90)

            pygame.draw.rect(surface, bg_color, rect, border_radius=8)
            pygame.draw.rect(surface, border_color, rect, width=2, border_radius=8)

            txt = self.font.render(label, True, (255, 255, 255) if is_hovered else (200, 210, 225))
            surface.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))

        # Instructions Footer
        info = self.font.render("Use Arrow Keys/Mouse to Navigate | ENTER to Select", True, (110, 125, 145))
        surface.blit(info, (surface.get_width() // 2 - info.get_width() // 2, surface.get_height() - 50))
