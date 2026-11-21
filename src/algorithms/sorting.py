"""
Act 5: Championship Sorting and Top-k Analytics.
Implements Section 4.6 and Section 5.5 of the specification.
Includes Merge Sort, Quick Sort (3-way partition), Heap Sort, and Top-k Heap Retrieval,
all using the exact unified Championship Comparator with operation counters.
"""

from typing import List, Callable, Optional, Tuple
from dataclasses import dataclass
import time
from src.core.models import ChampionshipEntry


@dataclass
class SortStats:
    algorithm: str
    comparisons: int = 0
    swaps: int = 0
    runtime_ms: float = 0.0


def championship_comparator(a: ChampionshipEntry, b: ChampionshipEntry, stats: Optional[SortStats] = None) -> int:
    """
    Unified strict total ordering comparator specified in Section 4.6:
    Returns negative if a should rank BEFORE b (a is better),
    positive if b should rank BEFORE a (b is better),
    or 0 if identical.
    
    Order of criteria:
    1. Points: Higher points rank first
    2. Wins: Higher race wins rank first
    3. Sum of finish positions: Lower sum ranks first
    4. Best fastest-lap time: Lower lap time ranks first
    5. Racer ID: Lower racer ID ranks first
    """
    if stats is not None:
        stats.comparisons += 1

    # 1. Higher total points
    if a.totalPoints != b.totalPoints:
        return -1 if a.totalPoints > b.totalPoints else 1

    # 2. Higher wins
    if a.wins != b.wins:
        return -1 if a.wins > b.wins else 1

    # 3. Lower sum of finish positions
    if a.sumOfFinishPositions != b.sumOfFinishPositions:
        return -1 if a.sumOfFinishPositions < b.sumOfFinishPositions else 1

    # 4. Lower best fastest lap
    if a.bestFastestLap != b.bestFastestLap:
        return -1 if a.bestFastestLap < b.bestFastestLap else 1

    # 5. Lower racer ID tie-breaker
    if a.racerId != b.racerId:
        return -1 if a.racerId < b.racerId else 1

    return 0


def merge_sort(entries: List[ChampionshipEntry]) -> Tuple[List[ChampionshipEntry], SortStats]:
    """
    Stable Merge Sort: O(n log n) time in all cases, O(n) auxiliary space.
    """
    stats = SortStats(algorithm="Merge Sort")
    t0 = time.perf_counter()

    def _merge_sort_rec(arr: List[ChampionshipEntry]) -> List[ChampionshipEntry]:
        if len(arr) <= 1:
            return list(arr)

        mid = len(arr) // 2
        left = _merge_sort_rec(arr[:mid])
        right = _merge_sort_rec(arr[mid:])

        merged: List[ChampionshipEntry] = []
        i = j = 0

        while i < len(left) and j < len(right):
            # If left is better or equal (stability preserving)
            if championship_comparator(left[i], right[j], stats) <= 0:
                merged.append(left[i])
                i += 1
            else:
                merged.append(right[j])
                j += 1

        merged.extend(left[i:])
        merged.extend(right[j:])
        return merged

    result = _merge_sort_rec(entries)
    stats.runtime_ms = (time.perf_counter() - t0) * 1000.0
    return result, stats


def quick_sort(entries: List[ChampionshipEntry]) -> Tuple[List[ChampionshipEntry], SortStats]:
    """
    Quick Sort with Dutch National Flag (3-way) partitioning to efficiently handle duplicates.
    Average O(n log n), worst-case O(n^2).
    """
    stats = SortStats(algorithm="Quick Sort")
    t0 = time.perf_counter()
    arr = list(entries)

    def _quick_sort_rec(low: int, high: int):
        if low >= high:
            return

        # Choose pivot (middle element)
        mid = (low + high) // 2
        arr[low], arr[mid] = arr[mid], arr[low]
        stats.swaps += 1
        pivot = arr[low]

        lt = low
        gt = high
        i = low + 1

        while i <= gt:
            cmp = championship_comparator(arr[i], pivot, stats)
            if cmp < 0:
                arr[lt], arr[i] = arr[i], arr[lt]
                stats.swaps += 1
                lt += 1
                i += 1
            elif cmp > 0:
                arr[i], arr[gt] = arr[gt], arr[i]
                stats.swaps += 1
                gt -= 1
            else:
                i += 1

        _quick_sort_rec(low, lt - 1)
        _quick_sort_rec(gt + 1, high)

    if arr:
        _quick_sort_rec(0, len(arr) - 1)

    stats.runtime_ms = (time.perf_counter() - t0) * 1000.0
    return arr, stats


def heap_sort(entries: List[ChampionshipEntry]) -> Tuple[List[ChampionshipEntry], SortStats]:
    """
    In-place Heap Sort: O(n log n) time, O(1) auxiliary space, not stable.
    Constructs a Max-Heap (where "max" means the worse entry in our ranking order),
    so that repeatedly swapping with the end results in ascending rank order.
    """
    stats = SortStats(algorithm="Heap Sort")
    t0 = time.perf_counter()
    arr = list(entries)
    n = len(arr)

    def _sift_down(start: int, end: int):
        root = start
        while True:
            child = 2 * root + 1
            if child > end:
                break
            # Find worse of left and right child (so worse bubbles to top)
            if child + 1 <= end:
                if championship_comparator(arr[child], arr[child + 1], stats) < 0:
                    child += 1
            # If child is worse than root, swap
            if championship_comparator(arr[root], arr[child], stats) < 0:
                arr[root], arr[child] = arr[child], arr[root]
                stats.swaps += 1
                root = child
            else:
                break

    # Build heap (heapify)
    for start in range((n - 2) // 2, -1, -1):
        _sift_down(start, n - 1)

    # Extract elements
    for end in range(n - 1, 0, -1):
        arr[0], arr[end] = arr[end], arr[0]
        stats.swaps += 1
        _sift_down(0, end - 1)

    stats.runtime_ms = (time.perf_counter() - t0) * 1000.0
    return arr, stats


def top_k_heap(entries: List[ChampionshipEntry], k: int) -> Tuple[List[ChampionshipEntry], SortStats]:
    """
    Top-k retrieval using a bounded heap of size k.
    Complexity: O(n log k) time, O(k) space.
    Returns the top k entries strictly sorted by the championship comparator.
    """
    stats = SortStats(algorithm="Top-k Heap")
    t0 = time.perf_counter()

    if k <= 0 or not entries:
        stats.runtime_ms = (time.perf_counter() - t0) * 1000.0
        return [], stats

    k = min(k, len(entries))

    # We maintain a max-heap of size k (where max is the worst among the top-k),
    # so we can quickly discard entries that are worse than the k-th best.
    class Node:
        def __init__(self, entry: ChampionshipEntry):
            self.entry = entry

        def __lt__(self, other: "Node"):
            # Reversed for max-heap behavior
            return championship_comparator(self.entry, other.entry, stats) > 0

    from src.core.min_heap import BinaryMinHeap
    heap = BinaryMinHeap[Node]()

    for i in range(k):
        heap.insert(Node(entries[i]))

    for i in range(k, len(entries)):
        curr = entries[i]
        worst_in_heap = heap.peek().entry
        # If curr is better than the worst in heap, replace
        if championship_comparator(curr, worst_in_heap, stats) < 0:
            heap.extract_min()
            heap.insert(Node(curr))

    # Extract all and sort in order
    top_items: List[ChampionshipEntry] = []
    while not heap.is_empty():
        top_items.append(heap.extract_min().entry)

    top_items.reverse()
    stats.runtime_ms = (time.perf_counter() - t0) * 1000.0
    return top_items, stats
