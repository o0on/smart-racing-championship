"""
Experiment 3: Empirical Study of 0/1 Knapsack DP vs Greedy Heuristic
Evaluates optimal DP against ratio-greedy heuristic, verifies against exhaustive search,
and demonstrates scenarios where greedy is strictly suboptimal.
"""

import time
import pandas as pd
from src.algorithms.resource_planning import PickupItem, knapsack_dp, knapsack_greedy, knapsack_exhaustive


def run_experiment_3() -> pd.DataFrame:
    print("Running Experiment 3: DP vs Greedy...")

    test_cases = [
        # 1. Official PDF Example:
        ("PDF Example", [
            PickupItem("A", cost=6, benefit=30),
            PickupItem("B", cost=5, benefit=24),
            PickupItem("C", cost=5, benefit=24),
        ], 10),

        # 2. Suboptimal Case 1: High ratio small item prevents higher sum
        ("Suboptimal 1", [
            PickupItem("X", cost=1, benefit=10),   # ratio 10.0
            PickupItem("Y", cost=10, benefit=90),  # ratio 9.0
            PickupItem("Z", cost=10, benefit=90),  # ratio 9.0
        ], 20),

        # 3. Suboptimal Case 2: Greedy traps in local optimum
        ("Suboptimal 2", [
            PickupItem("P1", cost=7, benefit=42),  # ratio 6.0
            PickupItem("P2", cost=4, benefit=23),  # ratio 5.75
            PickupItem("P3", cost=4, benefit=23),  # ratio 5.75
            PickupItem("P4", cost=4, benefit=23),  # ratio 5.75
        ], 12),

        # 4. Scaled dataset instance
        ("Scaled Instance", [
            PickupItem(f"Item_{i}", cost=(i % 7) + 1, benefit=((i * 3) % 19) + 5) for i in range(15)
        ], 25),
    ]

    records = []
    for name, items, budget in test_cases:
        dp_res = knapsack_dp(items, budget)
        greedy_res = knapsack_greedy(items, budget)
        exh_res = knapsack_exhaustive(items, budget) if len(items) <= 18 else None

        records.append({
            "Test_Case": name,
            "Items": len(items),
            "Budget": budget,
            "DP_Value": dp_res.max_value,
            "Greedy_Value": greedy_res.max_value,
            "Greedy_Suboptimal": greedy_res.max_value < dp_res.max_value,
            "Exhaustive_Matches_DP": (exh_res.max_value == dp_res.max_value) if exh_res else True,
            "DP_States": dp_res.states_computed,
            "DP_Time_ms": dp_res.runtime_ms,
            "Greedy_Time_ms": greedy_res.runtime_ms,
            "DP_Selected": [i.id for i in dp_res.selected_items],
            "Greedy_Selected": [i.id for i in greedy_res.selected_items],
        })

    df = pd.DataFrame(records)
    print(df.to_string(index=False))
    return df


if __name__ == "__main__":
    run_experiment_3()
