"""
2D renderer for Smart Racing Championship.
Renders themed level backgrounds, wide 4-lane textured road tracks, gas stations,
and props from Mini Pixel Pack 2/Levels and Props, plus 8-directional car sprites.
Supports responsive viewport scaling (including fullscreen) while keeping graph coordinates invariant.
"""

import math
import random
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
import pygame
from src.core.graph import TrackGraph
from src.core.models import Vertex, Edge, VertexType, EdgeStatus

LOGICAL_WIDTH = 1200.0
LOGICAL_HEIGHT = 800.0

# Color Palette
COLOR_BG = (18, 22, 28)
COLOR_ROAD = (45, 52, 64)
COLOR_ROAD_BORDER = (70, 80, 98)
COLOR_SHORTCUT = (210, 165, 45)
COLOR_BLOCKED = (200, 45, 45)
COLOR_RESTRICTED = (225, 165, 30)

COLOR_START = (46, 204, 113)
COLOR_FINISH = (241, 196, 15)
COLOR_CP_PENDING = (100, 110, 130)
COLOR_CP_NEXT = (52, 152, 219)
COLOR_FUEL = (41, 128, 185)
COLOR_NITRO = (230, 126, 34)
COLOR_DEAD_END = (192, 57, 43)

RACER_COLORS = [
    (231, 76, 60),    # Player 1: Crimson Red
    (52, 152, 219),   # Opponent 1: Cobalt Blue
    (46, 204, 113),   # Opponent 2: Emerald Green
    (241, 196, 15),   # Opponent 3: Solar Yellow
    (155, 89, 182),   # Extra / AI 4: Amethyst
]

CAR_SPRITE_FILES = [
    "Player_red (16 x 16).png",     # Player 1: Red
    "Player_blue (16 x 16).png",    # Opponent 1: Blue
    "Player_green (16 x 16).png",   # Opponent 2: Green
    "Player_yellow (16 x 16).png",  # Opponent 3: Yellow
    "Police (16 x 16).png",         # Extra / AI 4: Police
]
CAR_FRAME_SIZE = 16
CAR_DISPLAY_SIZE = 16
TILE_SIZE = 32  # 16x16 level tiles scaled 2x

# 4-lane track dimensions sized so all 4 cars fit side-by-side without roads overlapping
MAIN_ROAD_WIDTH = 54
MAIN_CURB_WIDTH = 62
SHORTCUT_ROAD_WIDTH = 44
SHORTCUT_CURB_WIDTH = 52
LANE_OFFSETS = [-18.0, -6.0, 6.0, 18.0]

THEME_SPECS = {
    "summer": {
        "road_file": "Summer_road (64 x 64).png",
        "road_crop_x": 8,
        "details_file": "Summer_details (16 x 16).png",
        "gas_file": "Summer_gas_station (128 x 304).png",
        "canopy_rect": (74, 146, 28, 12),
        "pump_rect": (85, 162, 11, 11),
        "curb_color": (196, 117, 64),
        "asphalt_color": (103, 97, 95),
    },
    "winter": {
        "road_file": "Winter_road (64 x 64).png",
        "road_crop_x": 8,
        "details_file": "Winter_details (16 x 16).png",
        "gas_file": "Winter_gas_station (128 x 304).png",
        "canopy_rect": (74, 146, 28, 12),
        "pump_rect": (85, 162, 11, 11),
        "curb_color": (31, 149, 225),
        "asphalt_color": (79, 104, 114),
    },
    "desert": {
        "road_file": "Desert_road (64 x 64).png",
        "road_crop_x": 8,
        "details_file": "Desert_details (16 x 16).png",
        "gas_file": "Desert_gas_station (128 x 304).png",
        "canopy_rect": (74, 146, 28, 12),
        "pump_rect": (85, 162, 11, 11),
        "curb_color": (132, 66, 57),
        "asphalt_color": (103, 97, 95),
    },
    "highway": {
        "road_file": "Highway_road (96 x 64).png",
        "road_crop_x": 24,
        "details_file": "Highway_water_color (16 x 16).png",
        "water_anim_file": "Highway_water_animation (16 x 16).png",
        "gas_file": "Highway_gas_station (176 x 352).png",
        "canopy_rect": (105, 162, 28, 12),
        "pump_rect": (116, 178, 11, 11),
        "curb_color": (166, 159, 150),
        "asphalt_color": (103, 97, 95),
    },
}


def _point_to_segment_dist_sq(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    len_sq = dx * dx + dy * dy
    if len_sq == 0:
        return (px - x1) ** 2 + (py - y1) ** 2
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / len_sq))
    proj_x = x1 + t * dx
    proj_y = y1 + t * dy
    return (px - proj_x) ** 2 + (py - proj_y) ** 2


class TrackRenderer:
    def __init__(self, font: Optional[pygame.font.Font] = None, small_font: Optional[pygame.font.Font] = None):
        self.font = font
        self.small_font = small_font
        root = Path(__file__).resolve().parents[2]
        self._assets_root = root / "assets" if (root / "assets").is_dir() else root / "Mini Pixel Pack 2"
        self.car_sprites: List[List[pygame.Surface]] = self._load_car_sprites()
        self.level_themes: Dict[str, Dict[str, Any]] = self._load_level_assets()
        self.misc_props: List[pygame.Surface] = self._load_misc_props()
        self._terrain_cache: Dict[Tuple, pygame.Surface] = {}
        self._edge_road_cache: Dict[Tuple, pygame.Surface] = {}

    @staticmethod
    def world_to_screen(x: float, y: float, width: int, height: int) -> Tuple[float, float]:
        return x * (width / LOGICAL_WIDTH), y * (height / LOGICAL_HEIGHT)

    @staticmethod
    def screen_to_world(sx: float, sy: float, width: int, height: int) -> Tuple[float, float]:
        return sx * (LOGICAL_WIDTH / max(1, width)), sy * (LOGICAL_HEIGHT / max(1, height))

    def _convert(self, surf: pygame.Surface, alpha: bool = True) -> pygame.Surface:
        if pygame.display.get_surface() is None:
            return surf
        return surf.convert_alpha() if alpha else surf.convert()

    def _load_car_sprites(self) -> List[List[pygame.Surface]]:
        """Loads 8-directional 16x16 car sprite sheets from Mini Pixel Pack 2."""
        assets_dir = self._assets_root / "Cars"
        if not assets_dir.is_dir():
            return []

        loaded: List[List[pygame.Surface]] = []
        for filename in CAR_SPRITE_FILES:
            path = assets_dir / filename
            if not path.is_file():
                continue
            sheet = pygame.image.load(str(path))
            sheet.set_colorkey((255, 255, 255))
            sheet = self._convert(sheet, alpha=True)
            num_frames = sheet.get_width() // CAR_FRAME_SIZE
            frames: List[pygame.Surface] = []
            for i in range(num_frames):
                frame = sheet.subsurface(pygame.Rect(i * CAR_FRAME_SIZE, 0, CAR_FRAME_SIZE, CAR_FRAME_SIZE))
                scaled = pygame.transform.scale(frame, (CAR_DISPLAY_SIZE, CAR_DISPLAY_SIZE))
                frames.append(scaled)
            if frames:
                loaded.append(frames)
        return loaded

    def _load_misc_props(self) -> List[pygame.Surface]:
        """Loads 16x16 props (boost, crack, oil, pad, arrow, barrier, ice, finish line)."""
        prop_path = self._assets_root / "Props" / "Misc_props (16 x 16).png"
        if not prop_path.is_file():
            return []
        sheet = pygame.image.load(str(prop_path))
        sheet.set_colorkey((255, 255, 255))
        sheet = self._convert(sheet, alpha=True)
        props: List[pygame.Surface] = []
        for i in range(sheet.get_width() // 16):
            tile = sheet.subsurface(pygame.Rect(i * 16, 0, 16, 16))
            props.append(pygame.transform.scale(tile, (24, 24)))
        return props

    def _build_four_lane_tile(self, road_strip: pygame.Surface, width: int, asphalt_color: Tuple[int, int, int]) -> pygame.Surface:
        """Constructs a crisp 4-lane vertical road tile using colors sampled from the level road asset."""
        white_line = tuple(road_strip.get_at((1, 0)))[:3]
        yellow_line = tuple(road_strip.get_at((22, 0)))[:3]

        tile = pygame.Surface((width, 64))
        tile.fill(asphalt_color)

        # Outer solid white edge stripes
        pygame.draw.rect(tile, white_line, (1, 0, 2, 64))
        pygame.draw.rect(tile, white_line, (width - 3, 0, 2, 64))

        # Dashed lane dividers at 25% and 75% across the 4 lanes
        q1 = width // 4
        q3 = (3 * width) // 4
        for y in range(4, 64, 14):
            pygame.draw.rect(tile, white_line, (q1, y, 1, 7))
            pygame.draw.rect(tile, white_line, (q3, y, 1, 7))

        # Double yellow centerline at 50%
        mid = width // 2
        pygame.draw.rect(tile, yellow_line, (mid - 2, 0, 1, 64))
        pygame.draw.rect(tile, yellow_line, (mid + 1, 0, 1, 64))

        return self._convert(tile, alpha=False)

    def _load_level_assets(self) -> Dict[str, Dict[str, Any]]:
        """Loads road strips, terrain detail tiles, and gas station props per theme."""
        levels_dir = self._assets_root / "Levels"
        if not levels_dir.is_dir():
            return {}

        themes: Dict[str, Dict[str, Any]] = {}
        for name, spec in THEME_SPECS.items():
            road_path = levels_dir / spec["road_file"]
            details_path = levels_dir / spec["details_file"]
            gas_path = levels_dir / spec["gas_file"]
            if not (road_path.is_file() and details_path.is_file()):
                continue

            road_img = self._convert(pygame.image.load(str(road_path)), alpha=False)
            road_strip = road_img.subsurface(pygame.Rect(spec["road_crop_x"], 0, 48, 64)).copy()
            main_tile = self._build_four_lane_tile(road_strip, MAIN_ROAD_WIDTH, spec["asphalt_color"])
            shortcut_tile = self._build_four_lane_tile(road_strip, SHORTCUT_ROAD_WIDTH, spec["asphalt_color"])

            details_img = self._convert(pygame.image.load(str(details_path)), alpha=False)
            terrain_tiles: List[pygame.Surface] = []
            for i in range(details_img.get_width() // 16):
                t = details_img.subsurface(pygame.Rect(i * 16, 0, 16, 16))
                terrain_tiles.append(pygame.transform.scale(t, (TILE_SIZE, TILE_SIZE)))

            if "water_anim_file" in spec:
                anim_path = levels_dir / spec["water_anim_file"]
                if anim_path.is_file():
                    anim_img = self._convert(pygame.image.load(str(anim_path)), alpha=False)
                    for i in range(anim_img.get_width() // 16):
                        t = anim_img.subsurface(pygame.Rect(i * 16, 0, 16, 16))
                        terrain_tiles.append(pygame.transform.scale(t, (TILE_SIZE, TILE_SIZE)))

            gas_canopy = None
            gas_pump = None
            if gas_path.is_file():
                gas_img = pygame.image.load(str(gas_path))
                cr = pygame.Rect(*spec["canopy_rect"])
                canopy_raw = gas_img.subsurface(cr).copy()
                gas_canopy = self._convert(pygame.transform.scale(canopy_raw, (34, 14)), alpha=True)

                pr = pygame.Rect(*spec["pump_rect"])
                pump_raw = gas_img.subsurface(pr).copy()
                pump_raw.set_colorkey(pump_raw.get_at((0, 0))[:3])
                gas_pump = self._convert(pygame.transform.scale(pump_raw, (20, 20)), alpha=True)

            themes[name] = {
                "road_strip": road_strip,
                "main_tile": main_tile,
                "shortcut_tile": shortcut_tile,
                "terrain_tiles": terrain_tiles,
                "gas_canopy": gas_canopy,
                "gas_pump": gas_pump,
                "curb_color": spec["curb_color"],
                "asphalt_color": spec["asphalt_color"],
            }
        return themes

    def _get_theme_name(self, graph: TrackGraph) -> str:
        name_lower = graph.name.lower()
        if "monza" in name_lower:
            return "summer"
        if "alpine" in name_lower:
            return "winter"
        if "cyber" in name_lower or "highway" in name_lower:
            return "highway"
        return "desert"

    def _get_terrain_surface(self, theme_name: str, graph: TrackGraph, width: int, height: int) -> pygame.Surface:
        cache_key = (theme_name, graph.name, len(graph.vertices), len(graph.edges), width, height)
        if cache_key in self._terrain_cache:
            return self._terrain_cache[cache_key]

        theme = self.level_themes[theme_name]
        tiles = theme["terrain_tiles"]
        base_tile = tiles[0]
        detail_tiles = tiles[1:]

        terrain = self._convert(pygame.Surface((width, height)), alpha=False)
        rng = random.Random(hash((theme_name, graph.name)) & 0xFFFFFFFF)

        edges_coords = []
        for e in graph.edges.values():
            u = graph.vertices.get(e.from_node)
            v = graph.vertices.get(e.to_node)
            if u and v:
                sx1, sy1 = self.world_to_screen(u.x, u.y, width, height)
                sx2, sy2 = self.world_to_screen(v.x, v.y, width, height)
                edges_coords.append((sx1, sy1, sx2, sy2))
        vertex_coords = [self.world_to_screen(v.x, v.y, width, height) for v in graph.vertices.values()]

        clearance_sq = 54.0 ** 2
        vertex_clearance_sq = 54.0 ** 2
        for gy in range(0, height, TILE_SIZE):
            for gx in range(0, width, TILE_SIZE):
                tile = base_tile
                if detail_tiles and rng.random() < 0.22:
                    cx, cy = gx + TILE_SIZE * 0.5, gy + TILE_SIZE * 0.5
                    near_road = any(_point_to_segment_dist_sq(cx, cy, x1, y1, x2, y2) < clearance_sq for x1, y1, x2, y2 in edges_coords)
                    near_vertex = any((cx - vx) ** 2 + (cy - vy) ** 2 < vertex_clearance_sq for vx, vy in vertex_coords)
                    if not near_road and not near_vertex:
                        if len(detail_tiles) > 1 and rng.random() < 0.28:
                            tile = detail_tiles[-1]
                        else:
                            tile = rng.choice(detail_tiles[:-1] if len(detail_tiles) > 1 else detail_tiles)
                terrain.blit(tile, (gx, gy))

        self._terrain_cache[cache_key] = terrain
        return terrain

    def _get_edge_road_surface(self, theme_name: str, edge: Edge, inner_dist: int, angle: float) -> pygame.Surface:
        road_w = SHORTCUT_ROAD_WIDTH if edge.isShortcut else MAIN_ROAD_WIDTH
        deg_bucket = round(math.degrees(angle), 1)
        key = (theme_name, inner_dist, deg_bucket, edge.isShortcut)

        if key not in self._edge_road_cache:
            theme = self.level_themes[theme_name]
            road_tile = theme["shortcut_tile"] if edge.isShortcut else theme["main_tile"]
            tiled = pygame.Surface((road_w, inner_dist), pygame.SRCALPHA)
            for y_off in range(0, inner_dist, 64):
                tiled.blit(road_tile, (0, y_off))
            rotated = self._convert(pygame.transform.rotate(tiled, -math.degrees(angle) - 90.0), alpha=True)
            self._edge_road_cache[key] = rotated

        return self._edge_road_cache[key]

    def draw_graph(self,
                   surface: pygame.Surface,
                   graph: TrackGraph,
                   highlight_path: Optional[List[int]] = None,
                   highlight_color: Tuple[int, int, int] = (0, 255, 200),
                   show_labels: bool = True) -> None:
        """Renders themed terrain, wide 4-lane track roads, dynamic hazards, and vertices."""
        width, height = surface.get_width(), surface.get_height()
        theme_name = self._get_theme_name(graph)
        use_level_assets = theme_name in self.level_themes

        screen_pos: Dict[int, Tuple[float, float]] = {
            vid: self.world_to_screen(v.x, v.y, width, height)
            for vid, v in graph.vertices.items()
        }

        if use_level_assets:
            terrain = self._get_terrain_surface(theme_name, graph, width, height)
            surface.blit(terrain, (0, 0))
            theme = self.level_themes[theme_name]
            self._draw_textured_edges(surface, graph, screen_pos, theme_name, theme, highlight_path, highlight_color)
        else:
            self._draw_procedural_edges(surface, graph, screen_pos, highlight_path, highlight_color)

        for vid, v in graph.vertices.items():
            sx, sy = screen_pos[vid]
            self._draw_vertex(surface, v, sx, sy, show_labels, theme_name if use_level_assets else None)

    def _draw_textured_edges(self,
                             surface: pygame.Surface,
                             graph: TrackGraph,
                             screen_pos: Dict[int, Tuple[float, float]],
                             theme_name: str,
                             theme: Dict[str, Any],
                             highlight_path: Optional[List[int]],
                             highlight_color: Tuple[int, int, int]) -> None:
        curb_color = theme["curb_color"]
        asphalt_color = theme["asphalt_color"]

        # Build undirected incident angle table per vertex so lane strips stop cleanly at Y/T junctions
        incident_angles: Dict[int, List[Tuple[int, float]]] = {}
        for edge in graph.edges.values():
            if edge.from_node not in screen_pos or edge.to_node not in screen_pos:
                continue
            sx1, sy1 = screen_pos[edge.from_node]
            sx2, sy2 = screen_pos[edge.to_node]
            ang = math.atan2(sy2 - sy1, sx2 - sx1)
            incident_angles.setdefault(edge.from_node, []).append((edge.id, ang))
            incident_angles.setdefault(edge.to_node, []).append((edge.id, (ang + math.pi) % (2 * math.pi)))

        def _end_trim(vid: int, edge_id: int, out_ang: float, road_w: int) -> float:
            min_diff = math.pi
            for other_id, other_ang in incident_angles.get(vid, ()):
                if other_id == edge_id:
                    continue
                diff = abs((out_ang - other_ang + math.pi) % (2 * math.pi) - math.pi)
                if diff < min_diff:
                    min_diff = diff
            half_w = road_w * 0.5
            tan_half = math.tan(max(0.24, min(math.pi * 0.48, min_diff * 0.5)))
            return max(half_w + 3.0, (half_w + 2.0) / tan_half)

        # Pass 1: Road curbs/shoulders and smooth vertex endpoint caps
        for edge in graph.edges.values():
            if edge.from_node not in screen_pos or edge.to_node not in screen_pos:
                continue
            sx1, sy1 = screen_pos[edge.from_node]
            sx2, sy2 = screen_pos[edge.to_node]
            outer_w = SHORTCUT_CURB_WIDTH if edge.isShortcut else MAIN_CURB_WIDTH
            shoulder = curb_color
            if edge.status == EdgeStatus.BLOCKED:
                shoulder = COLOR_BLOCKED
            elif edge.status == EdgeStatus.RESTRICTED:
                shoulder = COLOR_RESTRICTED
            elif edge.isShortcut:
                shoulder = COLOR_SHORTCUT
            pygame.draw.line(surface, shoulder, (sx1, sy1), (sx2, sy2), outer_w)
            pygame.draw.circle(surface, shoulder, (int(sx1), int(sy1)), outer_w // 2)
            pygame.draw.circle(surface, shoulder, (int(sx2), int(sy2)), outer_w // 2)

        # Pass 2: Seamless asphalt base across all segments & intersections (zero corner slivers)
        for edge in graph.edges.values():
            if edge.from_node not in screen_pos or edge.to_node not in screen_pos:
                continue
            sx1, sy1 = screen_pos[edge.from_node]
            sx2, sy2 = screen_pos[edge.to_node]
            road_w = SHORTCUT_ROAD_WIDTH if edge.isShortcut else MAIN_ROAD_WIDTH
            pygame.draw.line(surface, asphalt_color, (sx1, sy1), (sx2, sy2), road_w)
            pygame.draw.circle(surface, asphalt_color, (int(sx1), int(sy1)), road_w // 2)
            pygame.draw.circle(surface, asphalt_color, (int(sx2), int(sy2)), road_w // 2)

        # Pass 3: Trimmed 4-lane textured road surfaces so strips never overlap at junctions
        for edge in graph.edges.values():
            if edge.from_node not in screen_pos or edge.to_node not in screen_pos:
                continue
            sx1, sy1 = screen_pos[edge.from_node]
            sx2, sy2 = screen_pos[edge.to_node]
            dx, dy = sx2 - sx1, sy2 - sy1
            dist = math.hypot(dx, dy)
            if dist <= 1.0:
                continue
            angle = math.atan2(dy, dx)
            road_w = SHORTCUT_ROAD_WIDTH if edge.isShortcut else MAIN_ROAD_WIDTH
            t1 = _end_trim(edge.from_node, edge.id, angle, road_w)
            t2 = _end_trim(edge.to_node, edge.id, (angle + math.pi) % (2 * math.pi), road_w)
            max_trim = dist * 0.42
            t1 = min(t1, max_trim)
            t2 = min(t2, max_trim)
            inner_len = int(round(dist - t1 - t2))
            if inner_len < 6:
                continue
            rot_surf = self._get_edge_road_surface(theme_name, edge, inner_len, angle)
            ux, uy = dx / dist, dy / dist
            center_dist = t1 + inner_len * 0.5
            cx = int(round(sx1 + ux * center_dist))
            cy = int(round(sy1 + uy * center_dist))
            surface.blit(rot_surf, rot_surf.get_rect(center=(cx, cy)).topleft)

        # Pass 4: Dynamic status overlays, road props, and directional arrows
        for edge in graph.edges.values():
            if edge.from_node not in screen_pos or edge.to_node not in screen_pos:
                continue
            sx1, sy1 = screen_pos[edge.from_node]
            sx2, sy2 = screen_pos[edge.to_node]
            mid_x = int((sx1 + sx2) * 0.5)
            mid_y = int((sy1 + sy2) * 0.5)

            if edge.status == EdgeStatus.BLOCKED:
                pygame.draw.line(surface, COLOR_BLOCKED, (sx1, sy1), (sx2, sy2), 10)
                if len(self.misc_props) > 5:
                    barrier = self.misc_props[5]
                    surface.blit(barrier, barrier.get_rect(center=(mid_x, mid_y)).topleft)
            elif edge.status == EdgeStatus.RESTRICTED:
                pygame.draw.line(surface, COLOR_RESTRICTED, (sx1, sy1), (sx2, sy2), 6)

            if any(eff.get("hazard") for eff in edge.active_effects.values()) and len(self.misc_props) > 2:
                oil = self.misc_props[2]
                surface.blit(oil, oil.get_rect(center=(mid_x, mid_y)).topleft)

            if edge.directed:
                self._draw_arrow(surface, (sx1, sy1), (sx2, sy2), (240, 238, 236))

        # Highlighted route overlay (Track Explorer / Algorithm Lab)
        if highlight_path and len(highlight_path) > 1:
            pts = [screen_pos[vid] for vid in highlight_path if vid in screen_pos]
            if len(pts) > 1:
                pygame.draw.lines(surface, highlight_color, False, pts, 8)

    def _draw_procedural_edges(self,
                               surface: pygame.Surface,
                               graph: TrackGraph,
                               screen_pos: Dict[int, Tuple[float, float]],
                               highlight_path: Optional[List[int]],
                               highlight_color: Tuple[int, int, int]) -> None:
        path_edges = set()
        if highlight_path and len(highlight_path) > 1:
            for i in range(len(highlight_path) - 1):
                path_edges.add((highlight_path[i], highlight_path[i + 1]))
                path_edges.add((highlight_path[i + 1], highlight_path[i]))

        for edge in graph.edges.values():
            if edge.from_node not in screen_pos or edge.to_node not in screen_pos:
                continue
            sx1, sy1 = screen_pos[edge.from_node]
            sx2, sy2 = screen_pos[edge.to_node]

            width = MAIN_ROAD_WIDTH
            color = COLOR_ROAD
            if edge.status == EdgeStatus.BLOCKED:
                color = COLOR_BLOCKED
            elif edge.status == EdgeStatus.RESTRICTED:
                color = COLOR_RESTRICTED
            elif edge.isShortcut:
                color = COLOR_SHORTCUT
                width = SHORTCUT_ROAD_WIDTH

            if (edge.from_node, edge.to_node) in path_edges:
                color = highlight_color

            pygame.draw.line(surface, COLOR_ROAD_BORDER, (sx1, sy1), (sx2, sy2), width + 10)
            pygame.draw.line(surface, color, (sx1, sy1), (sx2, sy2), width)

            if edge.directed:
                self._draw_arrow(surface, (sx1, sy1), (sx2, sy2), color)

    def _draw_arrow(self, surface: pygame.Surface, start: Tuple[float, float], end: Tuple[float, float], color):
        mid_x = (start[0] + end[0]) / 2.0
        mid_y = (start[1] + end[1]) / 2.0
        angle = math.atan2(end[1] - start[1], end[0] - start[0])
        arrow_len = 14.0
        p1 = (mid_x + arrow_len * math.cos(angle), mid_y + arrow_len * math.sin(angle))
        p2 = (mid_x + arrow_len * math.cos(angle + 2.5), mid_y + arrow_len * math.sin(angle + 2.5))
        p3 = (mid_x + arrow_len * math.cos(angle - 2.5), mid_y + arrow_len * math.sin(angle - 2.5))
        pygame.draw.polygon(surface, color, [p1, p2, p3])

    def _draw_vertex(self,
                     surface: pygame.Surface,
                     v: Vertex,
                     sx: float,
                     sy: float,
                     show_labels: bool,
                     theme_name: Optional[str] = None):
        pos = (int(sx), int(sy))
        radius = 12
        color = COLOR_CP_PENDING

        if v.type == VertexType.START:
            color = COLOR_START
            radius = 15
        elif v.type == VertexType.FINISH:
            color = COLOR_FINISH
            radius = 15
        elif v.type == VertexType.CHECKPOINT:
            color = COLOR_CP_NEXT
            radius = 14
        elif v.type == VertexType.FUEL_STATION:
            color = COLOR_FUEL if v.active else (80, 80, 80)
            radius = 15
        elif v.type == VertexType.NITRO_PICKUP:
            color = COLOR_NITRO if v.active else (80, 80, 80)
            radius = 13
        elif v.type == VertexType.DEAD_END:
            color = COLOR_DEAD_END
            radius = 12

        if theme_name and theme_name in self.level_themes:
            theme = self.level_themes[theme_name]
            if v.type in (VertexType.START, VertexType.FINISH) and len(self.misc_props) > 7:
                finish_strip = self.misc_props[7]
                surface.blit(finish_strip, finish_strip.get_rect(center=pos).topleft)
                pygame.draw.circle(surface, color, pos, radius, 2)
            elif v.type == VertexType.FUEL_STATION and theme["gas_pump"] is not None:
                pygame.draw.circle(surface, color, pos, radius)
                pygame.draw.circle(surface, (255, 255, 255), pos, radius, 2)
                pump = theme["gas_pump"]
                surface.blit(pump, pump.get_rect(center=pos).topleft)
                if theme["gas_canopy"] is not None and v.active:
                    canopy = theme["gas_canopy"]
                    surface.blit(canopy, canopy.get_rect(center=(pos[0], pos[1] - 24)).topleft)
            elif v.type == VertexType.NITRO_PICKUP and len(self.misc_props) > 0:
                pygame.draw.circle(surface, color, pos, radius)
                pygame.draw.circle(surface, (255, 255, 255), pos, radius, 2)
                if v.active:
                    boost = self.misc_props[0]
                    surface.blit(boost, boost.get_rect(center=pos).topleft)
            else:
                pygame.draw.circle(surface, color, pos, radius)
                pygame.draw.circle(surface, (255, 255, 255), pos, radius, 2)
        else:
            pygame.draw.circle(surface, (color[0] // 3, color[1] // 3, color[2] // 3), pos, radius + 4)
            pygame.draw.circle(surface, color, pos, radius)
            pygame.draw.circle(surface, (255, 255, 255), pos, radius, 2)

        if v.type == VertexType.CHECKPOINT and v.checkpointOrder is not None and self.small_font:
            cp_num = self.small_font.render(str(v.checkpointOrder), True, (255, 255, 255))
            surface.blit(cp_num, (pos[0] - cp_num.get_width() // 2, pos[1] - cp_num.get_height() // 2))

        if show_labels and self.small_font:
            text_str = str(v.id)
            if v.type == VertexType.CHECKPOINT:
                text_str = f"CP{v.checkpointOrder}"
            elif v.type == VertexType.START:
                text_str = "START"
            elif v.type == VertexType.FINISH:
                text_str = "FINISH"
            elif v.type == VertexType.FUEL_STATION:
                text_str = "FUEL"
            elif v.type == VertexType.NITRO_PICKUP:
                text_str = "NITRO"

            txt = self.small_font.render(text_str, False, (245, 245, 245))
            extra_y = 20 if v.type == VertexType.FUEL_STATION else 4
            pill_y = pos[1] - radius - txt.get_height() - extra_y
            pill_rect = pygame.Rect(
                pos[0] - txt.get_width() // 2 - 5,
                pill_y,
                txt.get_width() + 10,
                txt.get_height() + 4
            )
            pygame.draw.rect(surface, (18, 22, 30), pill_rect, border_radius=4)
            surface.blit(txt, (pill_rect.x + 4, pill_rect.y + 1))

    def draw_car(self,
                 surface: pygame.Surface,
                 x: float,
                 y: float,
                 heading_angle: float,
                 racer_idx: int,
                 nitro_active: bool = False) -> None:
        """
        Draws a top-down racecar using the 8-directional sprites from Mini Pixel Pack 2,
        falling back to procedural vector rendering if sprites are unavailable.
        """
        if self.car_sprites:
            if nitro_active:
                back_angle = heading_angle + math.pi
                perp_angle = heading_angle + math.pi / 2.0
                base_x = x + 10.0 * math.cos(back_angle)
                base_y = y + 10.0 * math.sin(back_angle)
                tip_x = x + 21.0 * math.cos(back_angle)
                tip_y = y + 21.0 * math.sin(back_angle)
                wing = 4.5
                flame_pts = [
                    (base_x + wing * math.cos(perp_angle), base_y + wing * math.sin(perp_angle)),
                    (tip_x, tip_y),
                    (base_x - wing * math.cos(perp_angle), base_y - wing * math.sin(perp_angle)),
                ]
                pygame.draw.polygon(surface, (0, 200, 255), flame_pts)

            frames = self.car_sprites[racer_idx % len(self.car_sprites)]
            deg_from_up = (math.degrees(heading_angle) + 90.0) % 360.0
            frame_idx = int((deg_from_up + 22.5) // 45.0) % len(frames)
            sprite = frames[frame_idx]
            rect = sprite.get_rect(center=(int(x), int(y)))
            surface.blit(sprite, rect.topleft)
            return

        self._draw_procedural_car(surface, x, y, heading_angle, racer_idx, nitro_active)

    def _draw_procedural_car(self,
                             surface: pygame.Surface,
                             x: float,
                             y: float,
                             heading_angle: float,
                             racer_idx: int,
                             nitro_active: bool = False) -> None:
        """Fallback procedural top-down aerodynamic racecar."""
        color = RACER_COLORS[racer_idx % len(RACER_COLORS)]

        car_surf = pygame.Surface((48, 48), pygame.SRCALPHA)
        cx, cy = 24, 24

        wheel_color = (25, 25, 25)
        pygame.draw.rect(car_surf, wheel_color, (cx + 8, cy - 8, 5, 3))
        pygame.draw.rect(car_surf, wheel_color, (cx + 8, cy + 5, 5, 3))
        pygame.draw.rect(car_surf, wheel_color, (cx - 11, cy - 8, 6, 3))
        pygame.draw.rect(car_surf, wheel_color, (cx - 11, cy + 5, 6, 3))

        chassis_pts = [
            (cx + 12, cy),
            (cx + 6, cy - 6),
            (cx - 10, cy - 6),
            (cx - 10, cy + 6),
            (cx + 6, cy + 6),
        ]
        pygame.draw.polygon(car_surf, color, chassis_pts)
        pygame.draw.polygon(car_surf, (255, 255, 255), chassis_pts, 1)

        windshield_pts = [
            (cx + 4, cy),
            (cx - 1, cy - 3),
            (cx - 4, cy - 3),
            (cx - 4, cy + 3),
            (cx - 1, cy + 3),
        ]
        pygame.draw.polygon(car_surf, (20, 40, 50), windshield_pts)

        if nitro_active:
            flame_pts = [
                (cx - 10, cy - 3),
                (cx - 18, cy),
                (cx - 10, cy + 3),
            ]
            pygame.draw.polygon(car_surf, (0, 200, 255), flame_pts)

        rot_surf = pygame.transform.rotate(car_surf, -math.degrees(heading_angle))
        new_rect = rot_surf.get_rect(center=(int(x), int(y)))
        surface.blit(rot_surf, new_rect.topleft)
