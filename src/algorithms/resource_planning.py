"""
Act 3: Fuel and Nitro Planning - 0/1 Knapsack DP, Refueling DP, and Greedy Heuristic.
Implements Section 5.3 of the specification.
Includes exact table reconstruction, exhaustive search verification, and greedy comparisons.
"""

from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Optional
import time


@dataclass
class PickupItem:
    id: str
    cost: int        # Non-negative integer detour penalty (fuel/time units)
    benefit: float   # Non-negative value (speed boost / nitro charge benefit)
    name: str = ""

    @property
    def ratio(self) -> float:
        if self.cost == 0:
            return float('inf') if self.benefit > 0 else 0.0
        return self.benefit / self.cost


@dataclass
class DPResult:
    max_value: float
    selected_items: List[PickupItem]
    runtime_ms: float = 0.0
    states_computed: int = 0
    dp_table: Optional[List[List[float]]] = None


def knapsack_dp(items: List[PickupItem], budget: int, store_table: bool = True) -> DPResult:
    """
    0/1 Knapsack Dynamic Programming with optimal backtracking reconstruction.
    Recurrence: dp[i][b] = dp[i-1][b] if c_i > b else max(dp[i-1][b], dp[i-1][b - c_i] + v_i)
    Complexity: O(m * B) time and space.
    """
    t0 = time.perf_counter()
    m = len(items)
    B = budget

    # dp[i][b]: optimal value considering first i items with remaining budget b
    dp = [[0.0] * (B + 1) for _ in range(m + 1)]
    states_count = 0

    for i in range(1, m + 1):
        item = items[i - 1]
        c = item.cost
        v = item.benefit
        for b in range(B + 1):
            states_count += 1
            if c > b:
                dp[i][b] = dp[i - 1][b]
            else:
                without_item = dp[i - 1][b]
                with_item = dp[i - 1][b - c] + v
                dp[i][b] = max(without_item, with_item)

    # Reconstruct selected items
    selected: List[PickupItem] = []
    curr_b = B
    for i in range(m, 0, -1):
        if dp[i][curr_b] != dp[i - 1][curr_b]:
            item = items[i - 1]
            selected.append(item)
            curr_b -= item.cost

    selected.reverse()
    t_total = (time.perf_counter() - t0) * 1000.0

    return DPResult(
        max_value=dp[m][B],
        selected_items=selected,
        runtime_ms=t_total,
        states_computed=states_count,
        dp_table=dp if store_table else None
    )


def knapsack_greedy(items: List[PickupItem], budget: int) -> DPResult:
    """
    Greedy heuristic for 0/1 Knapsack:
    Sorts items by value-to-cost ratio (v_i / c_i) descending.
    Processes zero-cost positive-benefit items first.
    Deterministic tie-breaking by lower item ID.
    Complexity: O(m log m).
    """
    t0 = time.perf_counter()
    selected: List[PickupItem] = []
    total_value = 0.0
    remaining_budget = budget

    # 1. Take zero-cost positive-benefit items first
    positive_zero_cost = [it for it in items if it.cost == 0 and it.benefit > 0]
    positive_zero_cost.sort(key=lambda it: it.id)
    for it in positive_zero_cost:
        selected.append(it)
        total_value += it.benefit

    # 2. Filter candidate items with positive cost
    candidates = [it for it in items if it.cost > 0]
    # Sort by ratio descending, tie-break by item.id
    candidates.sort(key=lambda it: (-it.ratio, it.id))

    for it in candidates:
        if it.cost <= remaining_budget:
            selected.append(it)
            total_value += it.benefit
            remaining_budget -= it.cost

    t_total = (time.perf_counter() - t0) * 1000.0
    return DPResult(
        max_value=total_value,
        selected_items=selected,
        runtime_ms=t_total,
        states_computed=len(items)
    )


def knapsack_exhaustive(items: List[PickupItem], budget: int) -> DPResult:
    """
    Exhaustive brute-force search over all 2^m subsets.
    Used for verifying DP correctness on small instances.
    """
    t0 = time.perf_counter()
    best_value = 0.0
    best_subset: List[PickupItem] = []
    m = len(items)

    for mask in range(1 << m):
        current_cost = 0
        current_value = 0.0
        current_subset = []
        for i in range(m):
            if (mask >> i) & 1:
                current_cost += items[i].cost
                current_value += items[i].benefit
                current_subset.append(items[i])
        
        if current_cost <= budget and current_value > best_value:
            best_value = current_value
            best_subset = current_subset

    t_total = (time.perf_counter() - t0) * 1000.0
    return DPResult(
        max_value=best_value,
        selected_items=best_subset,
        runtime_ms=t_total,
        states_computed=1 << m
    )


def refueling_dp(fuel_legs: List[float], 
                  tank_capacity: int = 100, 
                  initial_fuel: int = 100, 
                  max_purchase: int = 40,
                  stop_delay_seconds: float = 8.0) -> Tuple[bool, float, List[int]]:
    """
    Implements Problem B: Refueling DP (Section 5.3).
    Route stops: fuel stations 0..m-1 followed by destination m.
    fuel_legs[j]: fuel required from station j to station j+1.
    State dp[j][f]: minimum additional stop time on arrival at stop j with fuel f.
    Returns: (is_feasible, total_stop_delay, purchase_schedule)
    """
    m = len(fuel_legs)
    C = tank_capacity

    # dp[j][f] -> min stop time to complete race from station j with arrival fuel f
    # j ranges from 0 to m. Base case: j = m (destination reached) cost = 0.
    dp = [{} for _ in range(m + 1)]
    choice = [{} for _ in range(m)]

    # At destination m, remaining stop delay is 0 for all feasible arrival fuel f >= 0
    for f in range(C + 1):
        dp[m][f] = 0.0

    # Backward DP from m-1 down to 0
    for j in range(m - 1, -1, -1):
        d_j = int(round(fuel_legs[j]))
        for f in range(C + 1):
            best_delay = float('inf')
            best_a = 0
            # Consider buying a units: 0 <= a <= min(C - f, max_purchase)
            max_buy = min(C - f, max_purchase)
            for a in range(max_buy + 1):
                f_after = f + a
                if f_after >= d_j:
                    f_next = f_after - d_j
                    if f_next in dp[j + 1]:
                        stop_time = stop_delay_seconds if a > 0 else 0.0
                        total = stop_time + dp[j + 1][f_next]
                        if total < best_delay:
                            best_delay = total
                            best_a = a
            if best_delay < float('inf'):
                dp[j][f] = best_delay
                choice[j][f] = best_a

    init_f = min(initial_fuel, C)
    if init_f not in dp[0]:
        return False, float('inf'), []

    # Forward recovery of purchase schedule
    schedule = []
    curr_f = init_f
    for j in range(m):
        a = choice[j][curr_f]
        schedule.append(a)
        curr_f = curr_f + a - int(round(fuel_legs[j]))

    return True, dp[0][init_f], schedule
