"""
Route cost calculation, attribute normalization, and preset weightings.
Implements Section 3.3 of the specification.
"""

from dataclasses import dataclass
from typing import Dict
from src.core.models import Edge, EdgeStatus


@dataclass
class CostWeights:
    w_d: float  # distance weight
    w_t: float  # travel time weight
    w_f: float  # fuel weight
    w_r: float  # difficulty penalty weight
    w_o: float  # obstacle penalty weight
    name: str = "Custom"


# Normalization reference baselines
D_REF: float = 300.0   # Reference max edge distance
T_REF: float = 15.0    # Reference max edge travel time in seconds
F_REF: float = 20.0    # Reference max fuel per edge
R_REF: float = 5.0     # Reference max base difficulty (1 to 5 scale)
O_REF: float = 2.0     # Reference max obstacle/restriction factor


COST_PRESETS: Dict[str, CostWeights] = {
    "Balanced": CostWeights(
        w_d=0.25, w_t=0.25, w_f=0.25, w_r=0.15, w_o=0.10, name="Balanced"
    ),
    "Speed": CostWeights(
        w_d=0.10, w_t=0.70, w_f=0.05, w_r=0.10, w_o=0.05, name="Speed"
    ),
    "Economy": CostWeights(
        w_d=0.10, w_t=0.10, w_f=0.65, w_r=0.10, w_o=0.05, name="Economy"
    ),
    "Safety": CostWeights(
        w_d=0.10, w_t=0.10, w_f=0.10, w_r=0.40, w_o=0.30, name="Safety"
    ),
}


def calculate_fuel_consumption(edge: Edge) -> float:
    """
    Fuel per edge = fuelCost * (1.0 + 0.1 * (difficulty - 1))
    as specified in Section 4.3.
    """
    diff = edge.effective_difficulty
    multiplier = 1.0 + 0.1 * (diff - 1)
    return edge.fuelCost * multiplier


def calculate_edge_cost(edge: Edge, weights: CostWeights) -> float:
    """
    Computes normalized non-negative scalar edge cost:
    cost(e) = w_d * D_norm + w_t * T_norm + w_f * F_norm + w_r * R_norm + w_o * O_norm
    """
    # 1. Distance component
    d_norm = edge.distance / D_REF

    # 2. Travel time component (affected by speed restrictions)
    t_norm = edge.effective_time / T_REF

    # 3. Fuel component
    f_val = calculate_fuel_consumption(edge)
    f_norm = f_val / F_REF

    # 4. Difficulty penalty
    r_norm = edge.effective_difficulty / R_REF

    # 5. Obstacle / Restriction penalty
    o_val = 0.0
    if edge.status == EdgeStatus.RESTRICTED:
        o_val += 1.0
    # Oil spills or hazards in active effects
    for eff in edge.active_effects.values():
        if eff.get("hazard"):
            o_val += 1.0
    o_norm = o_val / O_REF

    total_cost = (
        weights.w_d * d_norm +
        weights.w_t * t_norm +
        weights.w_f * f_norm +
        weights.w_r * r_norm +
        weights.w_o * o_norm
    )

    # Must be strictly non-negative for Dijkstra / A*
    return max(0.0, total_cost)


def get_min_cost_per_distance(edges: list, weights: CostWeights) -> float:
    """
    Computes the minimum cost-per-distance ratio across all valid edges in the graph.
    Used to scale Euclidean straight-line distance into an admissible lower bound for A*.
    h(u, goal) = euclidean_distance(u, goal) * min_ratio <= optimal_cost(u, goal).
    """
    min_ratio = float('inf')
    for e in edges:
        if e.distance > 0:
            c = calculate_edge_cost(e, weights)
            ratio = c / e.distance
            if ratio < min_ratio:
                min_ratio = ratio
    if min_ratio == float('inf') or min_ratio < 0:
        return 0.0
    return min_ratio
