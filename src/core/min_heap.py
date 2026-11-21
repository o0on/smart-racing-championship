"""
Generic Binary Min-Heap implementation built from scratch.
Provides O(log n) insert and extract_min, O(1) peek, and O(n) heapify.
Supports operation counting for experimental studies.
"""

from typing import Generic, TypeVar, List, Optional, Callable, Any

T = TypeVar("T")


class BinaryMinHeap(Generic[T]):
    def __init__(self, key: Optional[Callable[[T], Any]] = None):
        """
        :param key: Optional function to extract comparison key from element.
                    If None, elements are compared directly.
        """
        self._data: List[T] = []
        self._key = key if key is not None else (lambda x: x)
        # Performance / operation counters for benchmarks
        self.comparisons: int = 0
        self.swaps: int = 0

    def reset_counters(self) -> None:
        self.comparisons = 0
        self.swaps = 0

    def __len__(self) -> int:
        return len(self._data)

    def is_empty(self) -> bool:
        return len(self._data) == 0

    def peek(self) -> Optional[T]:
        if not self._data:
            return None
        return self._data[0]

    def insert(self, item: T) -> None:
        self._data.append(item)
        self._sift_up(len(self._data) - 1)

    def extract_min(self) -> Optional[T]:
        if not self._data:
            return None
        if len(self._data) == 1:
            return self._data.pop()
        
        min_val = self._data[0]
        self._data[0] = self._data.pop()
        self._sift_down(0)
        return min_val

    def _sift_up(self, idx: int) -> None:
        parent = (idx - 1) // 2
        while idx > 0:
            self.comparisons += 1
            if self._key(self._data[idx]) < self._key(self._data[parent]):
                self._swap(idx, parent)
                idx = parent
                parent = (idx - 1) // 2
            else:
                break

    def _sift_down(self, idx: int) -> None:
        n = len(self._data)
        while True:
            smallest = idx
            left = 2 * idx + 1
            right = 2 * idx + 2

            if left < n:
                self.comparisons += 1
                if self._key(self._data[left]) < self._key(self._data[smallest]):
                    smallest = left

            if right < n:
                self.comparisons += 1
                if self._key(self._data[right]) < self._key(self._data[smallest]):
                    smallest = right

            if smallest != idx:
                self._swap(idx, smallest)
                idx = smallest
            else:
                break

    def _swap(self, i: int, j: int) -> None:
        self.swaps += 1
        self._data[i], self._data[j] = self._data[j], self._data[i]

    @classmethod
    def heapify(cls, items: List[T], key: Optional[Callable[[T], Any]] = None) -> "BinaryMinHeap[T]":
        """Builds heap in O(n) time using bottom-up sift-down."""
        heap = cls(key=key)
        heap._data = list(items)
        n = len(heap._data)
        for i in range((n // 2) - 1, -1, -1):
            heap._sift_down(i)
        return heap
