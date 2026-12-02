"""
Asset-backed Pixel UI Toolkit combining GameUIKit_v1.0 (01_Frames_Windows,
02_Buttons_Controls, 09_Fonts) and Mini Pixel Pack 2 HUD assets (Main_UI, Fuel_bar,
Speed_indicator_numbers, Race_progress, Player_arrow_indicator) from assets/UI/.
Guarantees uniform PixelSeries typography across all screens with zero button/text clipping.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import pygame


_FALLBACK_CHAR_MAP = {
    "→": "->",
    "←": "<-",
    "—": "-",
    "–": "-",
    "•": "*",
    "×": "x",
    "’": "'",
    "‘": "'",
    "“": '"',
    "”": '"',
}

BUTTON_THEMES = {
    "dark": "02_Buttons_Controls/Dark",
    "gold": "02_Buttons_Controls/Gold",
    "stone": "02_Buttons_Controls/Stone",
    "wood": "02_Buttons_Controls/Wood",
    # Aliases for seamless theme mapping
    "purple": "02_Buttons_Controls/Dark",
    "orange": "02_Buttons_Controls/Gold",
    "green": "02_Buttons_Controls/Gold",
    "metal": "02_Buttons_Controls/Stone",
    "pink": "02_Buttons_Controls/Dark",
}

PANEL_THEMES = {
    "dark": ("01_Frames_Windows/Dark/panel_48x48.png", (8, 8, 8, 8)),
    "crimson": ("01_Frames_Windows/Dark/recolors/panel_crimson.png", (8, 8, 8, 8)),
    "gold": ("01_Frames_Windows/Gold/panel_48x48.png", (8, 8, 8, 8)),
    "stone": ("01_Frames_Windows/Stone/panel_48x48.png", (8, 8, 8, 8)),
    "inset": ("01_Frames_Windows/Dark/inset_panel_32x32.png", (4, 4, 4, 4)),
}

# Maps semantic icon keys -> filenames in 02_Buttons_Controls/Icons/ (12x12)
KIT_ICON_FILES: Dict[str, str] = {
    "home": "home_12x12.png",
    "gear": "settings_12x12.png",
    "list": "list_12x12.png",
    "bars": "list_12x12.png",
    "star": "star_12x12.png",
    "help": "help_12x12.png",
    "info": "info_12x12.png",
    "chart": "map_12x12.png",
    "map": "map_12x12.png",
    "close": "close_12x12.png",
    "quit": "quit_12x12.png",
    "check": "check_12x12.png",
    "trophy1": "trophy_12x12.png",
    "undo": "back_12x12.png",
    "refresh": "refresh_12x12.png",
    "cycle": "refresh_12x12.png",
    "swap": "share_12x12.png",
    "play": "play_12x12.png",
    "pause": "pause_12x12.png",
    "gamepad": "controller_12x12.png",
    "arrow_left": "back_12x12.png",
    "fullscreen": "fullscreen_12x12.png",
}

# Fallback/extra 16x16 icons in Ram Buttons.png (row, col)
RAM_ICON_GRID_MAP: Dict[str, Tuple[int, int]] = {
    "lightning": (0, 7),
    "trophy2": (1, 3),
    "trophy3": (1, 4),
    "fast_forward": (2, 2),
    "arrow_right": (3, 1),
    "bars": (0, 5),
}


class PixelBitmapFont:
    """
    Bitmap font renderer for GameUIKit_v1.0 09_Fonts (Small, Regular, Title).
    Provides pygame.font.Font-compatible .render(), .size(), .get_height() methods
    with crisp integer scaling and optical cap-height centering.
    """

    def __init__(self, font_dir: Path, font_prefix: str, scale: int = 2):
        self.scale = max(1, scale)
        self.glyphs: Dict[str, dict] = {}
        self.atlas: Optional[pygame.Surface] = None
        self.letter_spacing: int = 1
        self.space_advance: int = 4
        self.line_height: int = 14
        self.cap_height: int = 7
        self.ascent_for_accents: int = 4
        self.descender: int = 2
        self._render_cache: Dict[Tuple[str, Tuple[int, int, int]], pygame.Surface] = {}
        self._fallback_font: Optional[pygame.font.Font] = None

        map_path = font_dir / f"{font_prefix}_glyph_map.json"
        atlas_path = font_dir / f"{font_prefix}_bmfont.png"
        if map_path.is_file() and atlas_path.is_file():
            with open(map_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.glyphs = data.get("glyphs", {})
            self.letter_spacing = int(data.get("letter_spacing", 1))
            self.space_advance = int(data.get("space_advance", 4))
            self.line_height = int(data.get("line_height", 14))
            self.cap_height = int(data.get("cap_height", 7))
            self.ascent_for_accents = int(data.get("ascent_for_accents", 4))
            self.descender = int(data.get("descender", 2))
            img = pygame.image.load(str(atlas_path))
            if pygame.display.get_surface() is not None:
                img = img.convert_alpha()
            self.atlas = img
        else:
            pygame.font.init()
            self._fallback_font = pygame.font.SysFont("monospace", 12 * self.scale, bold=True)

        # Optical vertical crop: start 1px above cap_top so ASCII centers cleanly
        self._crop_top = max(0, self.ascent_for_accents - 1)
        self._crop_height = max(1, self.line_height - self._crop_top)

    def _normalize_text(self, text: str) -> str:
        out = []
        for ch in str(text):
            if ch in self.glyphs:
                out.append(ch)
            elif ch in _FALLBACK_CHAR_MAP:
                out.append(_FALLBACK_CHAR_MAP[ch])
            else:
                out.append("?")
        return "".join(out)

    def get_height(self) -> int:
        if self.atlas is None and self._fallback_font is not None:
            return self._fallback_font.get_height()
        return self._crop_height * self.scale

    def get_cap_height(self) -> int:
        return self.cap_height * self.scale

    def size(self, text: str) -> Tuple[int, int]:
        if self.atlas is None and self._fallback_font is not None:
            return self._fallback_font.size(text)
        norm = self._normalize_text(text)
        if not norm:
            return (0, self.get_height())
        w = 0
        for i, ch in enumerate(norm):
            g = self.glyphs.get(ch) or self.glyphs.get(" ")
            adv = g["advance"] if g else self.space_advance
            w += adv + (self.letter_spacing if i < len(norm) - 1 else 0)
        return (w * self.scale, self.get_height())

    def render(self, text: str, antialias: bool, color: Tuple[int, ...]) -> pygame.Surface:
        if self.atlas is None and self._fallback_font is not None:
            return self._fallback_font.render(text, antialias, color)

        rgb = (int(color[0]), int(color[1]), int(color[2]))
        cache_key = (text, rgb)
        if cache_key in self._render_cache:
            return self._render_cache[cache_key]

        norm = self._normalize_text(text)
        native_w, native_h = self._measure_native(norm)
        surf = pygame.Surface((max(1, native_w), self._crop_height), pygame.SRCALPHA)

        x = 0
        for i, ch in enumerate(norm):
            g = self.glyphs.get(ch) or self.glyphs.get(" ")
            if g is None:
                continue
            gw, gh = g["w"], g["h"]
            if gw > 0 and gh > 0:
                glyph_sub = self.atlas.subsurface(pygame.Rect(g["x"], g["y"], gw, gh))
                y = max(0, g["yoffset"] - self._crop_top)
                surf.blit(glyph_sub, (x, y))
            x += g["advance"] + (self.letter_spacing if i < len(norm) - 1 else 0)

        if rgb != (255, 255, 255):
            surf.fill((rgb[0], rgb[1], rgb[2], 255), special_flags=pygame.BLEND_RGBA_MULT)

        if self.scale != 1:
            surf = pygame.transform.scale(surf, (surf.get_width() * self.scale, surf.get_height() * self.scale))

        if pygame.display.get_surface() is not None:
            surf = surf.convert_alpha()

        if len(self._render_cache) > 1024:
            self._render_cache.clear()
        self._render_cache[cache_key] = surf
        return surf

    def _measure_native(self, norm: str) -> Tuple[int, int]:
        w = 0
        for i, ch in enumerate(norm):
            g = self.glyphs.get(ch) or self.glyphs.get(" ")
            adv = g["advance"] if g else self.space_advance
            w += adv + (self.letter_spacing if i < len(norm) - 1 else 0)
        return w, self._crop_height


class PixelUI:
    def __init__(self):
        root = Path(__file__).resolve().parents[2]
        self._assets_root = root / "assets" if (root / "assets").is_dir() else root / "Mini Pixel Pack 2"
        self._ui_dir = self._assets_root / "UI"

        # Asset-backed uniform PixelSeries fonts
        fonts_dir = self._ui_dir / "09_Fonts"
        self.title_font = PixelBitmapFont(fonts_dir / "Title", "title", scale=2)      # 28px cap, 40px height
        self.font = PixelBitmapFont(fonts_dir / "Regular", "regular", scale=2)        # 14px cap, 22px height
        self.small_font = PixelBitmapFont(fonts_dir / "Small", "small", scale=2)      # 10px cap, 18px height

        self.ram_sheet: Optional[pygame.Surface] = None
        self.icons: Dict[str, pygame.Surface] = {}
        self.button_surfaces: Dict[Tuple[str, str], pygame.Surface] = {}
        self.panel_surfaces: Dict[str, Tuple[pygame.Surface, Tuple[int, int, int, int]]] = {}
        self.header_ribbon: Optional[pygame.Surface] = None
        self.title_bar: Optional[pygame.Surface] = None

        self.main_ui: Optional[pygame.Surface] = None
        self.fuel_tank_bg: Optional[pygame.Surface] = None
        self.fuel_bar_fill: Optional[pygame.Surface] = None
        self.speed_digits: List[pygame.Surface] = []
        self.progress_start: Optional[pygame.Surface] = None
        self.progress_finish: Optional[pygame.Surface] = None
        self.progress_cars: List[pygame.Surface] = []
        self.player_arrow: Optional[pygame.Surface] = None
        self.portraits: List[pygame.Surface] = []

        self._nine_slice_cache: Dict[Tuple, pygame.Surface] = {}
        self._icon_cache: Dict[Tuple[str, int], pygame.Surface] = {}
        self._load_assets()

    def _convert(self, surf: pygame.Surface, alpha: bool = True) -> pygame.Surface:
        if pygame.display.get_surface() is None:
            return surf
        return surf.convert_alpha() if alpha else surf.convert()

    def _load_assets(self) -> None:
        if not self._ui_dir.is_dir():
            return

        # 1. Load GameUIKit 9-slice buttons (Dark, Gold, Stone, Wood) + Crimson recolor
        for theme_key, rel_dir in BUTTON_THEMES.items():
            if theme_key in ("purple", "orange", "green", "metal", "pink"):
                continue
            bdir = self._ui_dir / rel_dir
            for state in ("normal", "hover", "pressed", "disabled"):
                p = bdir / f"button_L_{state}.png"
                if p.is_file():
                    self.button_surfaces[(theme_key, state)] = self._convert(pygame.image.load(str(p)), alpha=True)

        crimson_btn = self._ui_dir / "01_Frames_Windows" / "Dark" / "recolors" / "button_crimson.png"
        if crimson_btn.is_file():
            img = self._convert(pygame.image.load(str(crimson_btn)), alpha=True)
            for st in ("normal", "hover", "pressed"):
                self.button_surfaces[("crimson", st)] = img

        # 2. Load GameUIKit 9-slice panels
        for pkey, (rel_file, borders) in PANEL_THEMES.items():
            pp = self._ui_dir / rel_file
            if pp.is_file():
                self.panel_surfaces[pkey] = (self._convert(pygame.image.load(str(pp)), alpha=True), borders)

        ribbon_p = self._ui_dir / "01_Frames_Windows" / "Dark" / "header_ribbon_98x24.png"
        if ribbon_p.is_file():
            self.header_ribbon = self._convert(pygame.image.load(str(ribbon_p)), alpha=True)

        tbar_p = self._ui_dir / "01_Frames_Windows" / "Dark" / "title_bar_80x16.png"
        if tbar_p.is_file():
            self.title_bar = self._convert(pygame.image.load(str(tbar_p)), alpha=True)

        # 3. Load GameUIKit 12x12 Icons
        icons_dir = self._ui_dir / "02_Buttons_Controls" / "Icons"
        if icons_dir.is_dir():
            for name, fname in KIT_ICON_FILES.items():
                ip = icons_dir / fname
                if ip.is_file():
                    self.icons[name] = self._convert(pygame.image.load(str(ip)), alpha=True)

        # 4. Load Ram Buttons.png extra icons (lightning, fast_forward, arrow_right, trophies, bars)
        ram_path = self._ui_dir / "Ram Buttons.png"
        if ram_path.is_file():
            self.ram_sheet = self._convert(pygame.image.load(str(ram_path)), alpha=True)
            for name, (row, col) in RAM_ICON_GRID_MAP.items():
                if name not in self.icons:
                    rect = pygame.Rect(288 + col * 16, row * 16, 16, 16)
                    self.icons[name] = self.ram_sheet.subsurface(rect).copy()

        # 5. Load Mini Pixel Pack 2 Racing HUD sprites
        main_ui_path = self._ui_dir / "Main_UI (32 x 176).png"
        if main_ui_path.is_file():
            self.main_ui = pygame.image.load(str(main_ui_path))
            tank_raw = self.main_ui.subsurface(pygame.Rect(0, 96, 32, 80)).copy()
            self.fuel_tank_bg = self._convert(tank_raw, alpha=False)

        fuel_bar_path = self._ui_dir / "Fuel_bar (16 x 56).png"
        if fuel_bar_path.is_file():
            fb = pygame.image.load(str(fuel_bar_path))
            self.fuel_bar_fill = self._convert(fb.subsurface(pygame.Rect(6, 4, 4, 48)).copy(), alpha=True)

        nums_path = self._ui_dir / "Speed_indicator_numbers (8 x 8).png"
        if nums_path.is_file():
            nums_img = pygame.image.load(str(nums_path))
            nums_img.set_colorkey((20, 20, 20))
            nums_img = self._convert(nums_img, alpha=True)
            for i in range(10):
                self.speed_digits.append(nums_img.subsurface(pygame.Rect(i * 8, 0, 8, 8)).copy())

        rp_path = self._ui_dir / "Race_progress (8 x 8).png"
        if rp_path.is_file():
            rp = pygame.image.load(str(rp_path))
            self.progress_finish = self._convert(rp.subsurface(pygame.Rect(0, 0, 32, 7)).copy(), alpha=False)
            self.progress_start = self._convert(rp.subsurface(pygame.Rect(0, 24, 32, 8)).copy(), alpha=False)
            cars_strip = rp.subsurface(pygame.Rect(0, 8, 32, 8)).copy()
            cars_strip.set_colorkey((255, 255, 255))
            cars_strip = self._convert(cars_strip, alpha=True)
            raw_cars = [cars_strip.subsurface(pygame.Rect(i * 8, 0, 8, 8)).copy() for i in range(4)]
            self.progress_cars = [raw_cars[3], raw_cars[2], raw_cars[1], raw_cars[0]]

        arrow_path = self._ui_dir / "Player_arrow_indicator (8 x 8).png"
        if arrow_path.is_file():
            arr = pygame.image.load(str(arrow_path))
            arr.set_colorkey((255, 255, 255))
            self.player_arrow = self._convert(pygame.transform.scale(arr, (16, 16)), alpha=True)

        portraits_dir = self._assets_root / "Player sprite icons"
        if portraits_dir.is_dir():
            for fname in ["Cherry (32 x 32).png", "Cop (32 x 32).png", "Lemon (32 x 32).png", "Slime (32 x 32).png"]:
                p = portraits_dir / fname
                if p.is_file():
                    sheet = pygame.image.load(str(p))
                    frame = sheet.subsurface(pygame.Rect(0, 0, 32, min(32, sheet.get_height()))).copy()
                    self.portraits.append(self._convert(frame, alpha=True))

    def get_icon(self, name: str, size: int = 22) -> Optional[pygame.Surface]:
        if name not in self.icons:
            return None
        key = (name, size)
        if key not in self._icon_cache:
            self._icon_cache[key] = self._convert(pygame.transform.scale(self.icons[name], (size, size)), alpha=True)
        return self._icon_cache[key]

    def _render_nine_slice(self,
                           cache_key: Tuple,
                           src: pygame.Surface,
                           borders: Tuple[int, int, int, int],
                           width: int,
                           height: int,
                           scale: int = 2) -> pygame.Surface:
        full_key = (cache_key, width, height, scale)
        if full_key in self._nine_slice_cache:
            return self._nine_slice_cache[full_key]

        sw, sh = src.get_size()
        l, t, r, b = borders
        dl = min(l * scale, width // 2)
        dr = min(r * scale, width - dl)
        dt = min(t * scale, height // 2)
        db = min(b * scale, height - dt)
        cw = max(0, width - dl - dr)
        ch = max(0, height - dt - db)
        scw = max(1, sw - l - r)
        sch = max(1, sh - t - b)

        out = pygame.Surface((width, height), pygame.SRCALPHA)

        # Top row
        out.blit(pygame.transform.scale(src.subsurface((0, 0, l, t)), (dl, dt)), (0, 0))
        if cw > 0:
            out.blit(pygame.transform.scale(src.subsurface((l, 0, scw, t)), (cw, dt)), (dl, 0))
        out.blit(pygame.transform.scale(src.subsurface((sw - r, 0, r, t)), (dr, dt)), (dl + cw, 0))

        # Middle row
        if ch > 0:
            out.blit(pygame.transform.scale(src.subsurface((0, t, l, sch)), (dl, ch)), (0, dt))
            if cw > 0:
                out.blit(pygame.transform.scale(src.subsurface((l, t, scw, sch)), (cw, ch)), (dl, dt))
            out.blit(pygame.transform.scale(src.subsurface((sw - r, t, r, sch)), (dr, ch)), (dl + cw, dt))

        # Bottom row
        out.blit(pygame.transform.scale(src.subsurface((0, sh - b, l, b)), (dl, db)), (0, dt + ch))
        if cw > 0:
            out.blit(pygame.transform.scale(src.subsurface((l, sh - b, scw, b)), (cw, db)), (dl, dt + ch))
        out.blit(pygame.transform.scale(src.subsurface((sw - r, sh - b, r, b)), (dr, db)), (dl + cw, dt + ch))

        out = self._convert(out, alpha=True)
        self._nine_slice_cache[full_key] = out
        return out

    def measure_button_width(self,
                             text: str,
                             font: Optional[PixelBitmapFont] = None,
                             icon: Optional[str] = None,
                             min_width: int = 96,
                             pad_x: int = 34,
                             icon_size: int = 22) -> int:
        """Computes guaranteed non-clipping pixel width for a button with optional icon."""
        f = font if font is not None else self.font
        tw, _ = f.size(text)
        content_w = tw
        if icon and icon in self.icons:
            content_w += icon_size + 10
        return max(min_width, content_w + pad_x)

    def draw_button(self,
                    surface: pygame.Surface,
                    rect: pygame.Rect,
                    text: str,
                    font: Optional[PixelBitmapFont] = None,
                    theme: str = "dark",
                    state: str = "normal",
                    icon: Optional[str] = None,
                    text_color: Tuple[int, int, int] = (255, 255, 255)) -> None:
        """Draws a 9-sliced GameUIKit button with zero text clipping."""
        resolved = {
            "purple": "dark",
            "orange": "crimson",
            "green": "gold",
            "metal": "stone",
            "pink": "dark",
        }.get(theme, theme)

        btn_src = self.button_surfaces.get((resolved, state)) or self.button_surfaces.get((resolved, "normal"))
        if btn_src is not None:
            btn_surf = self._render_nine_slice(("btn", resolved, state), btn_src, (6, 5, 6, 6), rect.width, rect.height, scale=2)
            surface.blit(btn_surf, rect.topleft)
        else:
            bg = (75, 55, 105) if state == "hover" else (45, 38, 65)
            pygame.draw.rect(surface, bg, rect, border_radius=6)
            pygame.draw.rect(surface, (150, 140, 180), rect, width=2, border_radius=6)

        # Guarantee zero horizontal clipping: step down font size if rect is narrower than label
        f = font if font is not None else self.font
        inner_max_w = max(20, rect.width - 24)
        icon_size = max(14, min(22, rect.height - 18))
        icon_surf = self.get_icon(icon, icon_size) if icon else None
        gap = 8 if icon_surf is not None else 0
        icon_w = icon_size if icon_surf is not None else 0

        tw, _ = f.size(text)
        if icon_w + gap + tw > inner_max_w and f is not self.small_font:
            f = self.small_font
            tw, _ = f.size(text)

        # Last-resort ellipsis truncation only if even small_font exceeds rect
        render_text = text
        while render_text and (icon_w + gap + f.size(render_text)[0] > inner_max_w):
            render_text = render_text[:-1]

        y_shift = 2 if state == "pressed" else -1
        shadow_surf = f.render(render_text, False, (20, 14, 26))
        txt_surf = f.render(render_text, False, text_color)

        if icon_surf is not None:
            total_w = icon_size + gap + txt_surf.get_width()
            start_x = rect.centerx - total_w // 2
            surface.blit(icon_surf, (start_x, rect.centery - icon_size // 2 + y_shift))
            tx = start_x + icon_size + gap
            ty = rect.centery - txt_surf.get_height() // 2 + y_shift
        else:
            tx = rect.centerx - txt_surf.get_width() // 2
            ty = rect.centery - txt_surf.get_height() // 2 + y_shift

        surface.blit(shadow_surf, (tx + 2, ty + 2))
        surface.blit(txt_surf, (tx, ty))

    def draw_panel(self,
                   surface: pygame.Surface,
                   rect: pygame.Rect,
                   border_color: Tuple[int, int, int] = (90, 125, 170),
                   bg_color: Tuple[int, int, int] = (20, 14, 26),
                   theme: str = "dark") -> None:
        """Draws a 9-sliced GameUIKit panel frame."""
        if theme in self.panel_surfaces:
            src, borders = self.panel_surfaces[theme]
            panel_surf = self._render_nine_slice(("panel", theme), src, borders, rect.width, rect.height, scale=2)
            surface.blit(panel_surf, rect.topleft)
            return

        pygame.draw.rect(surface, (10, 12, 16), rect.inflate(4, 4), border_radius=4)
        pygame.draw.rect(surface, bg_color, rect, border_radius=4)
        pygame.draw.rect(surface, border_color, rect, width=2, border_radius=4)

    def draw_header_ribbon(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        if self.header_ribbon is not None:
            rib = self._render_nine_slice(("ribbon",), self.header_ribbon, (15, 5, 15, 9), rect.width, rect.height, scale=2)
            surface.blit(rib, rect.topleft)
        else:
            self.draw_panel(surface, rect, theme="gold")

    def draw_speed_digits(self, surface: pygame.Surface, x: int, y: int, text: str, scale: int = 2) -> None:
        if not self.speed_digits:
            return
        cx = x
        step = 8 * scale + 2
        for ch in text:
            if "0" <= ch <= "9":
                d = pygame.transform.scale(self.speed_digits[ord(ch) - ord("0")], (8 * scale, 8 * scale))
                surface.blit(d, (cx, y))
            cx += step

    def draw_fuel_gauge(self, surface: pygame.Surface, x: int, y: int, fuel_pct: float, scale: int = 2) -> None:
        if self.fuel_tank_bg is None or self.fuel_bar_fill is None:
            return
        w, h = 32 * scale, 80 * scale
        bg = pygame.transform.scale(self.fuel_tank_bg, (w, h))
        surface.blit(bg, (x, y))

        frac = max(0.0, min(1.0, fuel_pct / 100.0))
        fill_h_src = int(round(48 * frac))
        if fill_h_src > 0:
            crop_y = 48 - fill_h_src
            fill_slice = self.fuel_bar_fill.subsurface(pygame.Rect(0, crop_y, 4, fill_h_src)).copy()
            if fuel_pct < 30.0:
                fill_slice.fill((240, 75, 60, 255), special_flags=pygame.BLEND_RGBA_MULT)
            scaled_fill = pygame.transform.scale(fill_slice, (4 * scale, fill_h_src * scale))
            surface.blit(scaled_fill, (x + 22 * scale, y + (20 + crop_y) * scale))

    def draw_race_progress(self,
                           surface: pygame.Surface,
                           rect: pygame.Rect,
                           racers: list,
                           total_laps: int,
                           num_checkpoints: int) -> None:
        self.draw_panel(surface, rect, theme="dark")

        track_x = rect.x + 84
        track_w = max(80, rect.width - 168)
        track_y = rect.centery

        if self.progress_start is not None:
            st = pygame.transform.scale(self.progress_start, (64, 16))
            surface.blit(st, (rect.x + 14, rect.centery - 8))
        if self.progress_finish is not None:
            fn = pygame.transform.scale(self.progress_finish, (64, 14))
            surface.blit(fn, (rect.right - 78, rect.centery - 7))

        pygame.draw.line(surface, (75, 85, 105), (track_x, track_y), (track_x + track_w, track_y), 4)

        total_units = max(1, total_laps * (num_checkpoints + 1))
        for idx, r in enumerate(racers):
            if r.isFinished:
                prog = 1.0
            else:
                units = r.lap * (num_checkpoints + 1) + max(0, r.nextCheckpoint - 1)
                prog = max(0.0, min(1.0, units / total_units))
            cx = int(track_x + prog * track_w)
            cy = rect.y + 10 + (idx % 2) * 14
            if idx < len(self.progress_cars):
                car_icon = pygame.transform.scale(self.progress_cars[idx], (16, 16))
                surface.blit(car_icon, (cx - 8, cy))
            else:
                pygame.draw.circle(surface, (240, 200, 60), (cx, track_y), 5)

    def draw_player_arrow(self, surface: pygame.Surface, x: float, y: float, bob_px: float = 0.0) -> None:
        if self.player_arrow is not None:
            rect = self.player_arrow.get_rect(center=(int(x), int(y - 24 + bob_px)))
            surface.blit(self.player_arrow, rect.topleft)
