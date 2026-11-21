"""
Experiment 5: Empirical Study of Championship Sorting and Top-k Heap Retrieval
Compares Merge Sort, Quick Sort (3-way), and Heap Sort across random, sorted, reverse-sorted,
and duplicate-heavy datasets. Compares full sorting against size-k heap retrieval.
"""

import time
import random
import pandas as pd
from typing import List
from src.core.models import ChampionshipEntry
from src.algorithms.sorting import merge_sort, quick_sort, heap_sort, top_k_heap, championship_comparator


def generate_championship_entries(n: int, distribution: str = "random") -> List[ChampionshipEntry]:
    entries: List[ChampionshipEntry] = []
    for i in range(n):
        if distribution == "sorted":
            # Best points first
            pts = 1000 - i
            wins = 100 - (i // 10)
        elif distribution == "reverse":
            pts = i
            wins = i // 10
        elif distribution == "duplicate_heavy":
            # All have identical points and wins (forces deep tie-breakers)
            pts = 50
            wins = 2
        else:  # random
            pts = random.randint(0, 100)
            wins = random.randint(0, 5)

        entries.append(ChampionshipEntry(
            racerId=i + 1,
            racerName=f"Racer_{i+1}",
            totalPoints=pts,
            wins=wins,
            sumOfFinishPositions=random.randint(1, 20) if distribution != "duplicate_heavy" else 10,
            bestFastestLap=round(random.uniform(50.0, 90.0), 2) if distribution != "duplicate_heavy" else 65.50
        ))
    return entries


def run_experiment_5() -> pd.DataFrame:
    print("Running Experiment 5: Sorting and Top-k...")
    sizes = [50, 200, 1000]
    distributions = ["random", "sorted", "reverse", "duplicate_heavy"]
    records = []

    for n in sizes:
        for dist in distributions:
            entries = generate_championship_entries(n, dist)

            # 1. Merge Sort
            res_merge, stats_merge = merge_sort(entries)

            # 2. Quick Sort
            res_quick, stats_quick = quick_sort(entries)

            # 3. Heap Sort
            res_heap, stats_heap = heap_sort(entries)

            # 4. Top-k (k=5 and k=n//2)
            k_val = min(5, n)
            res_topk, stats_topk = top_k_heap(entries, k=k_val)

            # Verify that all 3 complete sorts match exactly
            match_all = True
            for m_item, q_item, h_item in zip(res_merge, res_quick, res_heap):
                if m_item.racerId != q_item.racerId or m_item.racerId != h_item.racerId:
                    match_all = False
                    break

            # Verify Top-k equals first k entries of full sort
            topk_valid = True
            for i in range(k_val):
                if res_topk[i].racerId != res_merge[i].racerId:
                    topk_valid = False
                    break

            records.append({
                "N": n,
                "Distribution": dist,
                "Merge_Time_ms": stats_merge.runtime_ms,
                "Merge_Comps": stats_merge.comparisons,
                "Quick_Time_ms": stats_quick.runtime_ms,
                "Quick_Comps": stats_quick.comparisons,
                "Heap_Time_ms": stats_heap.runtime_ms,
                "Heap_Comps": stats_heap.comparisons,
                "TopK_Time_ms": stats_topk.runtime_ms,
                "All_Sorts_Agree": match_all,
                "TopK_Matches_Full_Sort": topk_valid
            })

    df = pd.DataFrame(records)
    print(df.to_string(index=False))
    return df


if __name__ == "__main__":
    run_experiment_5()
