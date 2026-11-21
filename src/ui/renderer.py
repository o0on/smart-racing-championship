"""
High-performance procedural 2D vector renderer for Smart Racing Championship.
Renders track graph networks, dynamic road conditions, checkpoints, services,
and procedural racing cars without needing external image sprite assets.
"""

import pygame
import math
from typing import Dict, List, Tuple, Optional
from src.core.graph import TrackGraph
from src.core.models import Vertex, Edge, VertexType, EdgeStatus, Racer

# Color Palette (Dark Theme / Cyber-Motorsport Aesthetic)
COLOR_BG = (18, 22, 28)
COLOR_ROAD = (45, 52, 64)
COLOR_ROAD_BORDER = (70, 80, 98)
COLOR_SHORTCUT = (180, 140, 20)
COLOR_BLOCKED = (220, 45, 45)
COLOR_RESTRICTED = (220, 160, 30)

COLOR_START = (46, 204, 113)
COLOR_FINISH = (241, 196, 15)
COLOR_CP_PENDING = (100, 110, 130)
COLOR_CP_NEXT = (52, 152, 219)
COLOR_CP_DONE = (39, 174, 96)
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


class TrackRenderer:
    def __init__(self, font: Optional[pygame.font.Font] = None, small_font: Optional[pygame.font.Font] = None):
        self.font = font
        self.small_font = small_font

    def draw_graph(self, 
                   surface: pygame.Surface, 
                   graph: TrackGraph, 
                   highlight_path: Optional[List[int]] = None,
                   highlight_color: Tuple[int, int, int] = (0, 255, 200),
                   show_labels: bool = True) -> None:
        """Renders all roads, shortcuts, blocked paths, and vertices."""
        # 1. Draw Edges
        path_edges = set()
        if highlight_path and len(highlight_path) > 1:
            for i in range(len(highlight_path) - 1):
                path_edges.add((highlight_path[i], highlight_path[i + 1]))
                path_edges.add((highlight_path[i + 1], highlight_path[i]))

        for edge in graph.edges.values():
            u = graph.vertices.get(edge.from_node)
            v = graph.vertices.get(edge.to_node)
            if not u or not v:
                continue

            # Determine road color & width
            width = 8
            color = COLOR_ROAD

            if edge.status == EdgeStatus.BLOCKED:
                color = COLOR_BLOCKED
            elif edge.status == EdgeStatus.RESTRICTED:
                color = COLOR_RESTRICTED
            elif edge.isShortcut:
                color = COLOR_SHORTCUT
                width = 6

            is_highlighted = (edge.from_node, edge.to_node) in path_edges
            if is_highlighted:
                color = highlight_color
                width = 10

            # Draw outer asphalt / road body
            pygame.draw.line(surface, COLOR_ROAD_BORDER, (u.x, u.y), (v.x, v.y), width + 4)
            pygame.draw.line(surface, color, (u.x, u.y), (v.x, v.y), width)

            # Draw direction arrow if directed
            if edge.directed:
                self._draw_arrow(surface, (u.x, u.y), (v.x, v.y), color)

        # 2. Draw Vertices
        for v in graph.vertices.values():
            self._draw_vertex(surface, v, show_labels)

    def _draw_arrow(self, surface: pygame.Surface, start: Tuple[float, float], end: Tuple[float, float], color):
        mid_x = (start[0] + end[0]) / 2.0
        mid_y = (start[1] + end[1]) / 2.0
        angle = math.atan2(end[1] - start[1], end[0] - start[0])
        arrow_len = 10.0
        p1 = (mid_x + arrow_len * math.cos(angle), mid_y + arrow_len * math.sin(angle))
        p2 = (mid_x + arrow_len * math.cos(angle + 2.5), mid_y + arrow_len * math.sin(angle + 2.5))
        p3 = (mid_x + arrow_len * math.cos(angle - 2.5), mid_y + arrow_len * math.sin(angle - 2.5))
        pygame.draw.polygon(surface, color, [p1, p2, p3])

    def _draw_vertex(self, surface: pygame.Surface, v: Vertex, show_labels: bool):
        pos = (int(v.x), int(v.y))
        radius = 12
        color = COLOR_CP_PENDING

        if v.type == VertexType.START:
            color = COLOR_START
            radius = 14
        elif v.type == VertexType.FINISH:
            color = COLOR_FINISH
            radius = 14
        elif v.type == VertexType.CHECKPOINT:
            color = COLOR_CP_NEXT
        elif v.type == VertexType.FUEL_STATION:
            color = COLOR_FUEL if v.active else (80, 80, 80)
            radius = 13
        elif v.type == VertexType.NITRO_PICKUP:
            color = COLOR_NITRO if v.active else (80, 80, 80)
            radius = 11
        elif v.type == VertexType.DEAD_END:
            color = COLOR_DEAD_END
            radius = 12

        # Outer glow ring
        pygame.draw.circle(surface, (color[0] // 3, color[1] // 3, color[2] // 3), pos, radius + 4)
        pygame.draw.circle(surface, color, pos, radius)
        pygame.draw.circle(surface, (255, 255, 255), pos, radius, 2)

        # Label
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

            txt = self.small_font.render(text_str, True, (240, 240, 240))
            surface.blit(txt, (pos[0] - txt.get_width() // 2, pos[1] - radius - 14))

    def draw_car(self, 
                 surface: pygame.Surface, 
                 x: float, 
                 y: float, 
                 heading_angle: float, 
                 racer_idx: int, 
                 nitro_active: bool = False) -> None:
        """
        Draws a procedurally styled top-down aerodynamic racecar.
        Includes chassis, front wing, cockpit windshield, and nitro exhaust flame.
        """
        color = RACER_COLORS[racer_idx % len(RACER_COLORS)]
        car_len = 24.0
        car_wid = 14.0

        # Create car surface with alpha
        car_surf = pygame.Surface((48, 48), pygame.SRCALPHA)
        cx, cy = 24, 24

        # Wheels (black rectangles)
        wheel_color = (25, 25, 25)
        # Front left/right
        pygame.draw.rect(car_surf, wheel_color, (cx + 8, cy - 8, 5, 3))
        pygame.draw.rect(car_surf, wheel_color, (cx + 8, cy + 5, 5, 3))
        # Rear left/right
        pygame.draw.rect(car_surf, wheel_color, (cx - 11, cy - 8, 6, 3))
        pygame.draw.rect(car_surf, wheel_color, (cx - 11, cy + 5, 6, 3))

        # Main Chassis Body
        chassis_pts = [
            (cx + 12, cy),          # Front nose
            (cx + 6, cy - 6),       # Front left corner
            (cx - 10, cy - 6),      # Rear left corner
            (cx - 10, cy + 6),      # Rear right corner
            (cx + 6, cy + 6),       # Front right corner
        ]
        pygame.draw.polygon(car_surf, color, chassis_pts)
        pygame.draw.polygon(car_surf, (255, 255, 255), chassis_pts, 1)

        # Cockpit Windshield (tinted dark cyan)
        windshield_pts = [
            (cx + 4, cy),
            (cx - 1, cy - 3),
            (cx - 4, cy - 3),
            (cx - 4, cy + 3),
            (cx - 1, cy + 3),
        ]
        pygame.draw.polygon(car_surf, (20, 40, 50), windshield_pts)

        # Nitro Flame Effect
        if nitro_active:
            flame_pts = [
                (cx - 10, cy - 3),
                (cx - 18, cy),
                (cx - 10, cy + 3),
            ]
            pygame.draw.polygon(car_surf, (0, 200, 255), flame_pts)

        # Rotate car to heading angle
        rot_surf = pygame.transform.rotate(car_surf, -math.degrees(heading_angle))
        new_rect = rot_surf.get_rect(center=(int(x), int(y)))
        surface.blit(rot_surf, new_rect.topleft)
