"""
Screen 1: Main Menu
Pixel-art motorsport menu styled uniformly with GameUIKit_v1.0 frames, buttons, and PixelSeries fonts.
"""

import math
from pathlib import Path
import pygame
from typing import Callable, Dict, Any, Optional, Tuple
from src.ui.theme import PixelUI
from src.ui.renderer import TrackRenderer


class MainMenuScreen:
    def __init__(self,
                 on_navigate: Callable[[str, Dict[str, Any]], None],
                 font,
                 big_font,
                 ui: Optional[PixelUI] = None,
                 renderer: Optional[TrackRenderer] = None):
        self.on_navigate = on_navigate
        self.ui = ui if ui is not None else PixelUI()
        self.font = self.ui.font if font is None else font
        self.big_font = self.ui.title_font if big_font is None else big_font
        self.renderer = renderer
        self.pressed_idx: Optional[int] = None
        self.anim_time: float = 0.0
        self._bg_raw: Optional[pygame.Surface] = self._load_background()
        self._bg_cache: Dict[Tuple[int, int], pygame.Surface] = {}

        # (label, action, theme, icon)
        self.buttons = [
            ("Start Championship", "SELECT_CIRCUIT_CHAMPIONSHIP", "gold", "trophy1"),
            ("Quick Race (Monza)", "START_QUICK_RACE", "wood", "gamepad"),
            ("Track Explorer & Route Planner", "TRACK_EXPLORER", "dark", "chart"),
            ("Algorithm Lab & Visualizer", "ALGORITHM_LAB", "stone", "swap"),
            ("Championship Dashboard", "DASHBOARD", "dark", "bars"),
            ("Quit", "QUIT", "crimson", "close"),
        ]
        self.selected_idx = 0

    def _load_background(self) -> Optional[pygame.Surface]:
        root = Path(__file__).resolve().parents[3]
        bg_path = root / "assets" / "background-menu.jpg"
        if not bg_path.is_file():
            return None
        img = pygame.image.load(str(bg_path))
        if pygame.display.get_surface() is not None:
            img = img.convert()
        return img

    def _get_bg_surface(self, w: int, h: int) -> Optional[pygame.Surface]:
        if self._bg_raw is None:
            return None
        if (w, h) in self._bg_cache:
            return self._bg_cache[(w, h)]

        iw, ih = self._bg_raw.get_size()
        scale = max(w / max(1, iw), h / max(1, ih))
        sw, sh = int(round(iw * scale)), int(round(ih * scale))
        scaled = pygame.transform.smoothscale(self._bg_raw, (sw, sh))

        out = pygame.Surface((w, h))
        out.blit(scaled, ((w - sw) // 2, (h - sh) // 2))

        # Subtle dark scrim so pixel panels and text stay crisp over the neon backdrop
        scrim = pygame.Surface((w, h), pygame.SRCALPHA)
        scrim.fill((12, 8, 22, 65))
        out.blit(scrim, (0, 0))
        if pygame.display.get_surface() is not None:
            out = out.convert()

        self._bg_cache[(w, h)] = out
        return out

    def _get_button_rect(self, index: int, size: Tuple[int, int]) -> pygame.Rect:
        w, h = size
        max_w = max(
            self.ui.measure_button_width(lbl, self.font, icon, min_width=460, pad_x=64)
            for lbl, _, _, icon in self.buttons
        )
        btn_h = 56
        spacing = 66
        start_y = max(248, int(h * 0.32))
        return pygame.Rect((w - max_w) // 2, start_y + index * spacing, max_w, btn_h)

    def handle_event(self, event: pygame.event.Event) -> None:
        surf = pygame.display.get_surface()
        size = surf.get_size() if surf else (1200, 800)

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected_idx = (self.selected_idx - 1) % len(self.buttons)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected_idx = (self.selected_idx + 1) % len(self.buttons)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                _, action, _, _ = self.buttons[self.selected_idx]
                self.on_navigate(action, {})
            elif event.key == pygame.K_ESCAPE:
                self.on_navigate("QUIT", {})

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            for i in range(len(self.buttons)):
                if self._get_button_rect(i, size).collidepoint(mx, my):
                    self.selected_idx = i
                    self.pressed_idx = i
                    break

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            mx, my = event.pos
            if self.pressed_idx is not None:
                i = self.pressed_idx
                self.pressed_idx = None
                if self._get_button_rect(i, size).collidepoint(mx, my):
                    _, action, _, _ = self.buttons[i]
                    self.on_navigate(action, {})

    def update(self, dt: float) -> None:
        self.anim_time += dt

    def render(self, surface: pygame.Surface) -> None:
        w, h = surface.get_size()
        bg = self._get_bg_surface(w, h)
        if bg is not None:
            surface.blit(bg, (0, 0))
        else:
            surface.fill((20, 14, 26))

        # Title Card sized dynamically to title text
        title = self.big_font.render("SMART RACING CHAMPIONSHIP", False, (247, 214, 90))
        title_shadow = self.big_font.render("SMART RACING CHAMPIONSHIP", False, (43, 30, 47))
        sub = self.font.render("The Algorithmic Racing Challenge  |  DAA Project", False, (223, 226, 232))

        box_w = max(760, title.get_width() + 96, sub.get_width() + 96)
        title_box = pygame.Rect((w - box_w) // 2, max(44, int(h * 0.07)), box_w, 160)
        self.ui.draw_panel(surface, title_box, theme="dark")

        # Header ribbon behind subtitle
        ribbon = pygame.Rect(title_box.centerx - (sub.get_width() + 90) // 2, title_box.y + 72, sub.get_width() + 90, 40)
        self.ui.draw_header_ribbon(surface, ribbon)

        tx = w // 2 - title.get_width() // 2
        ty = title_box.y + 20
        surface.blit(title_shadow, (tx + 2, ty + 2))
        surface.blit(title, (tx, ty))
        surface.blit(sub, (w // 2 - sub.get_width() // 2, ribbon.centery - sub.get_height() // 2 - 2))

        # Mini animated car showcase inside bottom of title card
        if self.renderer and self.renderer.car_sprites:
            for idx in range(4):
                cx = title_box.centerx - 120 + idx * 80
                cy = title_box.bottom - 22 + math.sin(self.anim_time * 4.0 + idx) * 2.0
                self.renderer.draw_car(surface, cx, cy, heading_angle=0.0, racer_idx=idx, nitro_active=(idx == 0))

        # Menu Panel Backdrop behind buttons
        first_r = self._get_button_rect(0, (w, h))
        last_r = self._get_button_rect(len(self.buttons) - 1, (w, h))
        menu_frame = pygame.Rect(first_r.x - 24, first_r.y - 22, first_r.width + 48, last_r.bottom - first_r.y + 44)
        self.ui.draw_panel(surface, menu_frame, theme="dark")

        mx, my = pygame.mouse.get_pos()
        for i, (label, _, theme, icon) in enumerate(self.buttons):
            rect = self._get_button_rect(i, (w, h))
            is_hover = rect.collidepoint(mx, my) or (i == self.selected_idx)
            state = "pressed" if self.pressed_idx == i else ("hover" if is_hover else "normal")
            self.ui.draw_button(surface, rect, label, self.font, theme=theme, state=state, icon=icon)

        # Footer Panel
        footer_txt = self.font.render("Up/Down or Mouse: Navigate  |  ENTER: Select  |  F11: Fullscreen  |  ESC: Quit", False, (223, 226, 232))
        footer_rect = pygame.Rect((w - footer_txt.get_width() - 48) // 2, h - 62, footer_txt.get_width() + 48, 42)
        self.ui.draw_panel(surface, footer_rect, theme="dark")
        surface.blit(footer_txt, (footer_rect.centerx - footer_txt.get_width() // 2, footer_rect.centery - footer_txt.get_height() // 2))
